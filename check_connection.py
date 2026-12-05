import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

try:
    supabase = create_client(url, key)
    result = supabase.table("ai_websites").select("id,name").limit(3).execute()

    print("SUPABASE SERVER CONNECTION SUCCESS!")
    print("AI Websites found:", len(result.data))
    for site in result.data:
        print(site["name"])

except Exception as e:
    print("CONNECTION ERROR:", e)