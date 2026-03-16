import os
import sys
import json
import csv
from google.cloud import bigquery
from google.oauth2 import service_account

# Ensure the credentials file exists
CREDENTIALS_PATH = os.path.join(os.path.dirname(__file__), "Lively Synapse Config.json")
if not os.path.exists(CREDENTIALS_PATH):
    print(f"Error: Credentials file not found at {CREDENTIALS_PATH}", file=sys.stderr)
    sys.exit(1)

# Authenticate with Google Cloud
try:
    credentials = service_account.Credentials.from_service_account_file(CREDENTIALS_PATH)
    client = bigquery.Client(credentials=credentials, project=credentials.project_id)
except Exception as e:
    print(f"Error authenticating with Google Cloud: {e}", file=sys.stderr)
    sys.exit(1)

def extract_top_developers():
    """
    Queries the public GHArchive dataset in BigQuery to find the top active open-source
    developers based on commit volume and PR activity over a specific time window.
    """
    print("🚀 Querying GHArchive via Google BigQuery...")
    
    # This query finds the top 50 users with the most PushEvents and PullRequestEvents
    # in the last few days (scanning a limited partition to minimize data processed for the free tier)
    query = """
    SELECT 
        actor.login AS github_username,
        COUNT(id) AS event_count
    FROM 
        `githubarchive.day.202403*`  -- Querying a few days in March 2024 as an example
    WHERE 
        type IN ('PushEvent', 'PullRequestEvent')
        AND actor.login NOT LIKE '%bot%'  -- Filter out automated bots
        AND actor.login NOT LIKE '%-bot'
    GROUP BY 
        github_username
    ORDER BY 
        event_count DESC
    LIMIT 50
    """

    try:
        query_job = client.query(query)
        results = query_job.result()
        
        usernames = []
        for row in results:
            usernames.append(row.github_username)
            print(f"- Found active user: {row.github_username} ({row.event_count} events)")
            
        # Save to CSV for the batch ingest script
        os.makedirs("targets", exist_ok=True)
        csv_path = "targets/github_users.csv"
        
        with open(csv_path, mode='w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(["github_username"])
            for user in usernames:
                writer.writerow([user])
                
        print(f"✅ Successfully extracted {len(usernames)} users and saved to {csv_path}")
        return usernames
        
    except Exception as e:
        print(f"❌ BigQuery extraction failed: {e}", file=sys.stderr)
        return []

if __name__ == "__main__":
    extract_top_developers()
