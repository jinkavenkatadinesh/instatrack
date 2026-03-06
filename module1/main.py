from api_client import GeoapifyClient
from database import insert_delivery, insert_gps_update, update_delivery_status, complete_delivery
from datetime import datetime, timedelta
import uuid
import joblib
from api_client import GeoapifyClient


model = joblib.load('../module2/best_eta_model.pkl')
le_dict = joblib.load('../module2/labelencoders.pkl')


def prepare_input(data, le_dict):
    categorical_cols = ['Weather', 'Traffic_Level', 'Time_of_Day', 'Vehicle_Type']
    for col in categorical_cols:
        if col in data:
            le = le_dict[col]
            data[col + '_enc'] = le.transform([data[col]])[0]
        else:
            raise KeyError(f"Column '{col}' missing in input data")
    feature_cols = [
        'Distance_km', 'Preparation_Time_min', 'Courier_Experience_yrs',
        'Weather_enc', 'Traffic_Level_enc', 'Time_of_Day_enc', 'Vehicle_Type_enc'
    ]
    return [data[col] for col in feature_cols]


def format_duration_and_eta(route_data):
    travel_time_seconds = route_data['sources_to_targets'][0][0]['time']
    travel_duration = timedelta(seconds=travel_time_seconds)
    distance_meters = route_data['sources_to_targets'][0][0]['distance']
    distance_km = distance_meters / 1000
    distance_str = f"{distance_km:.2f} km"
    hours, remainder = divmod(travel_time_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    travel_time_str = f"{int(hours)} hours {int(minutes)} minutes {int(seconds)} seconds"
    current_time = datetime.now()
    eta_time = current_time + travel_duration
    eta_str = eta_time.strftime("%I:%M:%S %p")
    start_time_str = current_time.strftime("%I:%M:%S %p")
    return distance_str, travel_time_str, start_time_str, eta_str


def format_seconds_to_hms(seconds):
    seconds = int(seconds)
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    return f"{hours} hours {minutes} minutes {secs} seconds"


def get_coordinates(client, input_str):
    input_str = input_str.strip()
    if "," in input_str:
        parts = input_str.split(",")
        if len(parts) == 2:
            try:
                lat = float(parts[0].strip())
                lon = float(parts[1].strip())
                return (lat, lon)
            except ValueError:
                pass
    if "," not in input_str:
        input_str = input_str + ", Andhra Pradesh"
    return client.forward_geocode(input_str)


def generate_tracking_number():
    return "INS" + uuid.uuid4().hex[:9].upper()


def main():
    print("Please enter inputs in one of the following formats:")
    print("- Latitude and longitude separated by a comma, e.g., '15.478569,78.483093'")
    print("- City name alone or with state, e.g., 'Nandyal' or 'Kurnool, Andhra Pradesh'")
    print()

    client = GeoapifyClient()

    origin_input = input("Enter origin (latitude,longitude OR city name): ").strip()
    dest_input = input("Enter destination (latitude,longitude OR city name): ").strip()

    try:
        origin_coords = get_coordinates(client, origin_input)
        destination_coords = get_coordinates(client, dest_input)

        tracking_number = generate_tracking_number()

        delivery_id = insert_delivery(tracking_number,
                                     origin_coords[0], origin_coords[1],
                                     destination_coords[0], destination_coords[1])

        print(f"\nTracking Number: {tracking_number}")
        print(f"Origin coordinates: {origin_coords}")
        print(f"Destination coordinates: {destination_coords}")

        # Use async get_route with thread pool
        future_route = client.get_route_async(origin_coords, destination_coords)
        route_data = future_route.result()  # Wait for network response

        distance_meters = route_data['sources_to_targets'][0][0]['distance']
        distance_km = distance_meters / 1000

        sample_data = {
            'Distance_km': distance_km,
            'Preparation_Time_min': 10,
            'Courier_Experience_yrs': 3,
            'Weather': 'Clear',
            'Traffic_Level': 'Medium',
            'Time_of_Day': 'Evening',
            'Vehicle_Type': 'Bike'
        }

        features = prepare_input(sample_data, le_dict)
        predicted_eta = model.predict([features])[0]
        formatted_eta = format_seconds_to_hms(predicted_eta)

        print(f"\nPredicted ETA delivery duration: {formatted_eta}")

        distance, duration, start_time, eta = format_duration_and_eta(route_data)

        print("\nRoute Summary:")
        print(f"Start Time: {start_time}")
        print(f"Estimated Arrival Time: {eta}")
        print(f"Distance: {distance}")
        print(f"Travel Time: {duration}")

        insert_gps_update(delivery_id, origin_coords[0], origin_coords[1])
        print("Inserted origin GPS update into database.")

        update_delivery_status(delivery_id, 'in_progress')
        print("Delivery status updated to 'in_progress' in database.")

        # Uncomment to mark delivery completed later
        # complete_delivery(delivery_id)
        # print("Delivery marked as completed in database.")

    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
