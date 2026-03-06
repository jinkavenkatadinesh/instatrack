from supabase import create_client
from config import SUPABASE_URL, SUPABASE_API_KEY
import pandas as pd

# Initialize Supabase client
supabase = create_client(SUPABASE_URL, SUPABASE_API_KEY)

def fetch_all_delivery_data(table_name='deliveries', batch_size=1000):
    """
    Fetch all delivery records from Supabase database using pagination.
    Returns concatenated pandas DataFrame with all rows.
    """
    all_data = []
    offset = 0
    while True:
        response = supabase.table(table_name).select('*').range(offset, offset + batch_size - 1).execute()
        if getattr(response, "error", None):
            raise Exception(f"Error fetching delivery data: {response.error}")
        data = response.data
        if not data:
            break
        all_data.extend(data)
        offset += batch_size

    if not all_data:
        raise Exception("No data retrieved from Supabase.")

    df = pd.DataFrame(all_data)
    for col in ['created_at', 'started_at', 'completed_at']:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors='coerce')
    return df

def save_eta_prediction(delivery_id, predicted_eta, table_name='eta_predictions'):
    """
    Saves a predicted ETA for a given delivery_id into Supabase.
    """
    import datetime
    now = datetime.datetime.utcnow().isoformat()
    payload = {
        'delivery_id': delivery_id,
        'predicted_eta': predicted_eta,
        'prediction_generated_at': now
    }
    response = supabase.table(table_name).insert(payload).execute()
    if getattr(response, "error", None):
        raise Exception(f"Error saving ETA prediction: {response.error}")
    return response.data
