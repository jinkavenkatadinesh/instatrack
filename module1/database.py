from supabase import create_client
from config import SUPABASE_URL, SUPABASE_API_KEY
import time
from datetime import datetime, timedelta

supabase = create_client(SUPABASE_URL, SUPABASE_API_KEY)

def insert_delivery(tracking_number, origin_lat, origin_lon, destination_lat, destination_lon):
    data = {
        "tracking_number": tracking_number,
        "origin_lat": origin_lat,
        "origin_lon": origin_lon,
        "destination_lat": destination_lat,
        "destination_lon": destination_lon,
        "status": "pending"
    }
    response = supabase.table("deliveries").insert(data).execute()
    if getattr(response, "error", None):
        raise Exception(f"Error inserting delivery: {response.error}")
    return response.data[0]["delivery_id"]

def insert_gps_update(delivery_id, latitude, longitude):
    data = {
        "delivery_id": delivery_id,
        "latitude": latitude,
        "longitude": longitude
    }
    response = supabase.table("gps_updates").insert(data).execute()
    if getattr(response, "error", None):
        raise Exception(f"Error inserting GPS update: {response.error}")

def update_delivery_status(delivery_id, status):
    response = supabase.table("deliveries").update({"status": status}).eq("delivery_id", delivery_id).execute()
    if getattr(response, "error", None):
        raise Exception(f"Error updating delivery status: {response.error}")

def get_delivery(delivery_id):
    response = supabase.table("deliveries").select("*").eq("delivery_id", delivery_id).execute()
    if getattr(response, "error", None):
        raise Exception(f"Error fetching delivery: {response.error}")
    return response.data[0] if response.data else None

def complete_delivery(delivery_id):
    completion_time = datetime.utcnow().isoformat()
    response = supabase.table("deliveries").select("started_at").eq("delivery_id", delivery_id).single().execute()
    delivery = response.data

    if delivery is None or delivery.get("started_at") is None:
        started_at = None
    else:
        started_at = delivery.get("started_at")

    actual_delivery_time = None
    if started_at:
        started_time = datetime.fromisoformat(started_at.rstrip('Z'))
        actual_seconds = (datetime.utcnow() - started_time).total_seconds()
        actual_delivery_time = f"interval '{int(actual_seconds)} seconds'"

    update_data = {
        "status": "completed",
        "completed_at": completion_time
    }
    if actual_delivery_time:
        update_data["actual_delivery_time"] = actual_delivery_time
    
    response = supabase.table("deliveries").update(update_data).eq("delivery_id", delivery_id).execute()
    if getattr(response, "error", None):
        raise Exception(f"Error completing delivery: {response.error}")


def check_and_complete_deliveries():
    while True:
        deliveries_response = supabase.table('deliveries').select('delivery_id, started_at')\
            .eq('status', 'in_progress').execute()
        
        if getattr(deliveries_response, "error", None):
            print(f"Error fetching deliveries: {deliveries_response.error}")
            time.sleep(60)
            continue
        
        deliveries = deliveries_response.data or []

        for delivery in deliveries:
            delivery_id = delivery.get('delivery_id')
            started_at = delivery.get('started_at')

            if not started_at:
                continue

            started_time = datetime.fromisoformat(started_at.rstrip('Z'))
            # Define fixed ETA duration (e.g., 1 hour = 3600 seconds)
            eta_time = started_time + timedelta(seconds=3600)

            if datetime.utcnow() >= eta_time:
                try:
                    complete_delivery(delivery_id)
                    print(f"Marked delivery {delivery_id} as completed.")
                except Exception as e:
                    print(f"Error completing delivery {delivery_id}: {e}")

        time.sleep(60)  # check every 60 seconds

if __name__ == "__main__":
    check_and_complete_deliveries()
