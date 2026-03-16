import os
import sys
import argparse
import requests
from dotenv import load_dotenv
from openai import OpenAI
import json
from database import insert_candidate

# Load environment variables
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

if not OPENAI_API_KEY:
    print("Error: OPENAI_API_KEY is missing from .env", file=sys.stderr)
    sys.exit(1)

# Initialize OpenAI Client
client = OpenAI(api_key=OPENAI_API_KEY)

# --- GitHub Integration ---
def fetch_github_data(username):
    print(f"Fetching GitHub data for: {username}...")
    headers = {
        "Accept": "application/vnd.github.v3+json",
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"token {GITHUB_TOKEN}"

    # 1. Get User Profile
    user_url = f"https://api.github.com/users/{username}"
    user_response = requests.get(user_url, headers=headers)
    if user_response.status_code != 200:
        print(f"Failed to fetch GitHub user {username}: {user_response.text}", file=sys.stderr)
        return None
    user_data = user_response.json()

    # 2. Get User Repos (Top 10 recently updated)
    repos_url = f"https://api.github.com/users/{username}/repos?sort=updated&per_page=10"
    repos_response = requests.get(repos_url, headers=headers)
    repos_data = repos_response.json() if repos_response.status_code == 200 else []

    extracted_repos = []
    for repo in repos_data:
        if not repo.get('fork', False): # Focus on original work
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


# --- Semantic Scholar Integration ---
def fetch_scholar_data(author_id):
    if not author_id:
        return None
    
    print(f"Fetching Semantic Scholar data for ID: {author_id}...")
    # Semantic Scholar allows fetching author details and their papers
    # We ask for a few paper fields, including abstract, year, and title
    url = f"https://api.semanticscholar.org/graph/v1/author/{author_id}?fields=name,affiliations,papers.title,papers.abstract,papers.year"
    
    response = requests.get(url)
    if response.status_code != 200:
        print(f"Failed to fetch Scholar data for {author_id}: {response.text}", file=sys.stderr)
        return None
    
    data = response.json()
    extracted_papers = []
    
    # Keep up to 5 of the most recent papers that have abstracts
    papers = data.get('papers', [])
    papers = [p for p in papers if p.get('abstract')]
    papers.sort(key=lambda x: x.get('year') or 0, reverse=True)
    
    for p in papers[:5]:
        extracted_papers.append({
            "title": p.get('title'),
            "year": p.get('year'),
            "abstract": p.get('abstract')
        })

    return {
        "name": data.get("name"),
        "affiliations": data.get("affiliations"),
        "top_papers": extracted_papers
    }


# --- AI Profiling (Summarization & Embeddings) ---
def generate_profile(github_data, scholar_data):
    print("Generating AI Skill Profile...")
    
    prompt = "Analyze the following developer and researcher data to create a dense, highly technical, one-paragraph summary of their capabilities, domain expertise, and what they build.\n\n"
    
    if github_data:
        prompt += f"GitHub Bio: {github_data.get('bio')}\n"
        prompt += f"Company: {github_data.get('company')}\n"
        prompt += "Notable Open Source Repositories:\n"
        for repo in github_data.get('top_repositories', []):
            prompt += f"- {repo['name']} ({repo['language']}): {repo['description']} ({repo['stars']} stars)\n"
            
    if scholar_data:
        prompt += f"\nResearch Name: {scholar_data.get('name')}\n"
        prompt += "Academic Papers:\n"
        for paper in scholar_data.get('top_papers', []):
            prompt += f"- Title: {paper['title']} ({paper['year']})\n  Abstract: {paper['abstract'][:300]}...\n"

    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo", # Using 3.5 turbo for faster/cheaper testing
            messages=[
                {"role": "system", "content": "You are an elite technical recruiter and principal engineer. You can perfectly synthesize code and research into precise, technical skill summaries."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=250,
            temperature=0.3
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Error generating AI profile: {e}", file=sys.stderr)
        return None

def generate_embedding(text):
    print("Generating Vector Embedding...")
    try:
        response = client.embeddings.create(
            input=text,
            model="text-embedding-3-small"
        )
        return response.data[0].embedding
    except Exception as e:
        print(f"Error generating embedding: {e}", file=sys.stderr)
        return None

# --- Main CLI ---
def main():
    parser = argparse.ArgumentParser(description="SkillSync Clone: Data Ingestion Engine Phase 1")
    parser.add_argument("--github", type=str, help="GitHub Username")
    parser.add_argument("--scholar", type=str, help="Semantic Scholar Author ID")
    parser.add_argument("--test-run", action="store_true", help="Run a test with a hardcoded profile")
    
    args = parser.parse_args()

    gh_username = None
    scholar_id = None

    if args.test_run:
        # Andrew Ng's Scholar ID (as a famous researcher example) and a well-known github
        gh_username = "karpathy" # Andrej Karpathy
        scholar_id = "144577824" # Andrej Karpathy Semantic Scholar ID (Approximate/Example)
        print("--- RUNNING TEST MODE ---")
        print(f"Target: GitHub={gh_username}, Scholar={scholar_id}")
    else:
        gh_username = args.github
        scholar_id = args.scholar

    if not gh_username and not scholar_id:
        parser.print_help()
        sys.exit(1)

    gh_data = fetch_github_data(gh_username) if gh_username else None
    sa_data = fetch_scholar_data(scholar_id) if scholar_id else None

    # We need at least one source to generate a profile
    if not gh_data and not sa_data:
        print("No data retrieved from any source. Exiting.", file=sys.stderr)
        sys.exit(1)

    profile_text = generate_profile(gh_data, sa_data)
    
    if profile_text:
        print("\n" + "="*50)
        print("🤖 GENERATED AI SKILL PROFILE")
        print("="*50)
        print(profile_text)
        print("="*50 + "\n")
        
        embedding_vector = generate_embedding(profile_text)
        if embedding_vector:
            print(f"✅ Generated Vector Embedding (Length: {len(embedding_vector)})")
            print(f"Sample values: {embedding_vector[:5]}...")
            
            # Save to Database
            insert_candidate(
                github_username=gh_username,
                scholar_id=scholar_id,
                name=sa_data.get('name') if sa_data else gh_data.get('name') if gh_data else None,
                bio=gh_data.get('bio') if gh_data else None,
                ai_profile_summary=profile_text,
                embedding=embedding_vector
            )

if __name__ == "__main__":
    main()
