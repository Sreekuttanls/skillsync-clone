import os
import sys
import requests
from dotenv import load_dotenv
from openai import OpenAI

# Load env variables
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("Error: SUPABASE_URL or SUPABASE_KEY missing in .env", file=sys.stderr)
    sys.exit(1)

openai_client = OpenAI(api_key=OPENAI_API_KEY)

# Supabase REST API Headers
headers = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

def insert_candidate(github_username, scholar_id, name, bio, ai_profile_summary, embedding):
    """Inserts a generated candidate profile into Supabase via REST API."""
    print("Inserting candidate profile into Supabase...")
    data = {
        "github_username": github_username,
        "scholar_id": scholar_id,
        "name": name,
        "bio": bio,
        "ai_profile_summary": ai_profile_summary,
        "embedding": embedding
    }
    
    try:
        url = f"{SUPABASE_URL}/rest/v1/candidates"
        response = requests.post(url, headers=headers, json=data)
        
        if response.status_code in (200, 201):
            print(f"✅ Successfully inserted candidate: {name or github_username}")
            return response.json()
        else:
            print(f"❌ Failed to insert candidate to Database: {response.text}", file=sys.stderr)
            return None
    except Exception as e:
        print(f"❌ Failed to insert candidate to Database: {e}", file=sys.stderr)
        return None

def bulk_insert_candidates(profiles: list):
    """Inserts an array of candidate dictionaries into Supabase via REST bulk insert."""
    if not profiles:
        return None
        
    print(f"Inserting {len(profiles)} candidate profiles into Supabase in bulk...")
    
    try:
        url = f"{SUPABASE_URL}/rest/v1/candidates"
        # Supabase REST API accepts a JSON array for bulk inserts
        response = requests.post(url, headers=headers, json=profiles)
        
        if response.status_code in (200, 201):
            print(f"✅ Successfully bulk inserted {len(profiles)} candidates")
            return response.json()
        else:
            print(f"❌ Failed to bulk insert candidates: {response.text}", file=sys.stderr)
            return None
    except Exception as e:
        print(f"❌ Failed to bulk insert to Database: {e}", file=sys.stderr)
        return None

def search_candidates(query_text, match_count=5):
    """Takes a natural language query, embeds it, and semantic searches Supabase via RPC."""
    print(f"Searching for: '{query_text}'...")
    
    # 1. Create embedding for the query
    try:
        response = openai_client.embeddings.create(
            input=query_text,
            model="text-embedding-3-small"
        )
        query_embedding = response.data[0].embedding
    except Exception as e:
        print(f"Error generating query embedding: {e}", file=sys.stderr)
        return None
    
    # 2. Search Supabase using the pgvector matched function via REST RPC
    try:
        url = f"{SUPABASE_URL}/rest/v1/rpc/match_candidates"
        payload = {
            "query_embedding": query_embedding,
            "match_threshold": 0.2, # Minimum similarity threshold
            "match_count": match_count
        }
        
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ Database search failed: {response.text}", file=sys.stderr)
            return None
    except Exception as e:
        print(f"❌ Database search failed: {e}", file=sys.stderr)
        return None


if __name__ == "__main__":
    # Test the search functionality if run standalone
    import argparse
    parser = argparse.ArgumentParser(description="SkillSync Clone: Semantic Database Search CLI")
    parser.add_argument("query", type=str, help="Search query (e.g., 'Rust engineer with distributed systems')")
    args = parser.parse_args()
    
    results = search_candidates(args.query)
    if results:
        print("\n=== SEARCH RESULTS ===")
        for i, match in enumerate(results):
            score = match.get("similarity", 0) * 100
            print(f"\n[{i+1}] {match.get('name') or match.get('github_username')} (Match: {score:.2f}%)")
            print(f"Summary: {match.get('ai_profile_summary')}")
            print("-" * 50)
    else:
        print("No matches found.")
