import os
import sys
import asyncio
import aiohttp
import json
from dotenv import load_dotenv
from openai import AsyncOpenAI
from database import bulk_insert_candidates

# Load environment variables
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

if not OPENAI_API_KEY:
    print("Error: OPENAI_API_KEY is missing from .env", file=sys.stderr)
    sys.exit(1)

# Initialize Async OpenAI Client
client = AsyncOpenAI(api_key=OPENAI_API_KEY)

# --- Async GitHub Integration ---
async def fetch_github_data(session, username):
    print(f"[GH] Fetching data for: {username}...")
    headers = {"Accept": "application/vnd.github.v3+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"token {GITHUB_TOKEN}"

    try:
        # 1. Get User Profile
        user_url = f"https://api.github.com/users/{username}"
        async with session.get(user_url, headers=headers) as response:
            if response.status != 200:
                print(f"[GH] Failed to fetch user {username}: {response.status}", file=sys.stderr)
                return None
            user_data = await response.json()

        # 2. Get User Repos (Top 10 recently updated)
        repos_url = f"https://api.github.com/users/{username}/repos?sort=updated&per_page=10"
        async with session.get(repos_url, headers=headers) as response:
            repos_data = await response.json() if response.status == 200 else []

        extracted_repos = []
        for repo in repos_data:
            if not repo.get('fork', False):
                extracted_repos.append({
                    "name": repo.get('name'),
                    "description": repo.get('description'),
                    "language": repo.get('language'),
                    "stars": repo.get('stargazers_count')
                })

        return {
            "bio": user_data.get("bio"),
            "blog": user_data.get("blog"),
            "company": user_data.get("company"),
            "top_repositories": extracted_repos
        }
    except Exception as e:
        print(f"[GH] Error fetching {username}: {e}", file=sys.stderr)
        return None

# --- Async OpenAlex Integration ---
async def fetch_openalex_data(session, author_id):
    print(f"[OA] Fetching academic data for: {author_id}...")
    try:
        url = f"https://api.openalex.org/authors/{author_id}"
        async with session.get(url, params={"mailto": "skillsync-clone@example.com"}) as response:
            if response.status != 200:
                print(f"[OA] Failed to fetch author {author_id}", file=sys.stderr)
                return None
            author_data = await response.json()
            
        return {
            "name": author_data.get("display_name"),
            "affiliations": [aff['institution']['display_name'] for aff in author_data.get("affiliations", [])],
            "works_count": author_data.get("works_count"),
            "cited_by_count": author_data.get("cited_by_count"),
            "summary_stats": author_data.get("summary_stats")
        }
    except Exception as e:
        print(f"[OA] Error fetching {author_id}: {e}", file=sys.stderr)
        return None

# --- Async AI Profiling ---
async def process_profile(session, source_type, identifier):
    
    gh_data = None
    oa_data = None
    
    # 1. Fetch Source Data
    if source_type == "github":
        gh_data = await fetch_github_data(session, identifier)
        if not gh_data:
            return None
    elif source_type == "openalex":
        oa_data = await fetch_openalex_data(session, identifier)
        if not oa_data:
            return None
            
    name = (oa_data.get('name') if oa_data else None) or (gh_data.get('name') if gh_data else identifier)

    # 2. Generate Summary via OpenAI Async
    print(f"[AI] Generating profile for {name}...")
    prompt = "Analyze the following data to create a dense, highly technical, one-paragraph summary of this person's capabilities, domain expertise, and what they build/research.\n\n"
    
    if gh_data:
        prompt += "--- GITHUB DEVELOPER DATA ---\n"
        prompt += f"GitHub Bio: {gh_data.get('bio')}\n"
        prompt += f"Company: {gh_data.get('company')}\n"
        prompt += "Notable Open Source Repositories:\n"
        for repo in gh_data.get('top_repositories', []):
            prompt += f"- {repo['name']} ({repo['language']}): {repo['description']} ({repo['stars']} stars)\n"
            
    if oa_data:
        prompt += "--- ACADEMIC RESEARCHER DATA ---\n"
        prompt += f"Name: {oa_data.get('name')}\n"
        prompt += f"Total Citations: {oa_data.get('cited_by_count')}\n"
        prompt += f"Total Works: {oa_data.get('works_count')}\n"
        prompt += f"Affiliations: {', '.join(oa_data.get('affiliations', []))}\n"

    try:
        response = await client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are an elite technical recruiter and principal engineer. You synthesize code and academic research projects into precise, technical skill summaries."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=250,
            temperature=0.3
        )
        profile_text = response.choices[0].message.content.strip()
    except Exception as e:
        print(f"[AI] Error generating AI profile for {name}: {e}", file=sys.stderr)
        return None

    # 3. Generate Embeddings Async
    try:
        embed_response = await client.embeddings.create(
            input=profile_text,
            model="text-embedding-3-small"
        )
        embedding_vector = embed_response.data[0].embedding
    except Exception as e:
        print(f"[AI] Error generating embedding for {name}: {e}", file=sys.stderr)
        return None

    # Assemble and return the complete profile mapping
    return {
        "github_username": identifier if source_type == "github" else None,
        "scholar_id": identifier if source_type == "openalex" else None,
        "name": name,
        "bio": gh_data.get('bio') if gh_data else None,
        "ai_profile_summary": profile_text,
        "embedding": embedding_vector
    }

# --- Main Batch Coordinator ---
async def run_batch_ingestion(targets: list):
    """
    targets: list of tuples -> [("github", "karpathy"), ("openalex", "A123"), ...]
    """
    print(f"🚀 Starting Batch Ingestion for {len(targets)} profiles...")
    
    async with aiohttp.ClientSession() as session:
        # Create a list of coroutines
        tasks = [process_profile(session, source_type, identifier) for source_type, identifier in targets]
        
        # Run them concurrently in chunks to not anger the OpenAI gods with free tier limits
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        valid_profiles = []
        for result in results:
            if isinstance(result, Exception):
                print(f"❌ Batch Task Exception: {result}")
            elif result is not None:
                valid_profiles.append(result)
                
    print(f"✅ Successfully processed {len(valid_profiles)} out of {len(targets)} profiles.")
    
    if valid_profiles:
        bulk_insert_candidates(valid_profiles)


if __name__ == "__main__":
    targets = []
    
    # 1. Load up to 10 targets from our BigQuery extraction
    try:
        import csv
        with open("targets/github_users.csv", mode='r') as f:
            reader = csv.reader(f)
            next(reader) # skip header
            for row in list(reader)[:10]: # Limiting to 10 for safe demo
                targets.append(("github", row[0]))
    except Exception as e:
        print(f"Could not load GitHub targets: {e}")

    # 2. Load up to 10 targets from our OpenAlex extraction
    try:
        with open("targets/scholar_authors.csv", mode='r') as f:
            reader = csv.reader(f)
            next(reader) 
            for row in list(reader)[:10]: # Limiting to 10 for safe demo
                targets.append(("openalex", row[0]))
    except Exception as e:
        print(f"Could not load OpenAlex targets: {e}")
        
    if not targets:
        print("No targets loaded.", file=sys.stderr)
        sys.exit(1)
        
    # Run the async event loop
    asyncio.run(run_batch_ingestion(targets))
