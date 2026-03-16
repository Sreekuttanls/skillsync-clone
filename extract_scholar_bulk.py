import os
import sys
import requests
import csv
import time

# To use OpenAlex's fast "Polite Pool", you simply need to provide an email
POLITE_EMAIL = "mailto:skillsync-clone@example.com" 

def extract_top_researchers():
    """
    Queries the OpenAlex API to find authors who have high-impact
    papers in "Artificial Intelligence" recently.
    """
    print("🎓 Querying OpenAlex API for top AI researchers...")
    
    # We will search for works (papers) that are highly cited and match the concept of "Artificial Intelligence"
    # Note: OpenAlex Concept ID for AI is C154945302
    url = "https://api.openalex.org/works"
    
    params = {
        "filter": "concepts.id:C154945302,publication_year:>2022",
        "sort": "cited_by_count:desc",
        "per-page": 50, # Get the top 50 most cited AI papers since 2022
        "mailto": POLITE_EMAIL
    }
    
    try:
        response = requests.get(url, params=params)
        
        if response.status_code != 200:
            print(f"❌ API Error: {response.text}", file=sys.stderr)
            return []
            
        data = response.json()
        works = data.get("results", [])
        
        print(f"Found {len(works)} highly cited AI papers.")
        
        # Extract unique author IDs from these top papers
        author_ids = set()
        
        for work in works:
            authorships = work.get("authorships", [])
            for auth in authorships:
                author = auth.get("author", {})
                aid = author.get("id")
                if aid:
                    # OpenAlex IDs look like 'https://openalex.org/A123456789'
                    # We only want the 'A123456789' part
                    clean_id = aid.split("/")[-1]
                    author_ids.add(clean_id)
        
        # Save to CSV
        os.makedirs("targets", exist_ok=True)
        csv_path = "targets/scholar_authors.csv"
        
        with open(csv_path, mode='w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(["openalex_id"])
            for aid in list(author_ids):
                writer.writerow([aid])
                
        print(f"✅ Successfully extracted {len(author_ids)} top AI researchers and saved to {csv_path}")
        return list(author_ids)
        
    except Exception as e:
        print(f"❌ OpenAlex extraction failed: {e}", file=sys.stderr)
        return []

if __name__ == "__main__":
    extract_top_researchers()
