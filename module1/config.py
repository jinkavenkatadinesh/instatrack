from dotenv import load_dotenv
import os

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_API_KEY = os.getenv("SUPABASE_API_KEY")
GEOAPIFY_API_KEY = os.getenv("GEOAPIFY_API_KEY")

if not SUPABASE_URL or not SUPABASE_API_KEY or not GEOAPIFY_API_KEY:
    raise ValueError("Please set SUPABASE_URL, SUPABASE_API_KEY and GEOAPIFY_API_KEY in your .env")
