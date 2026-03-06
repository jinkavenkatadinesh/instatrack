import joblib
import numpy as np

def prepare_input(data, le_dict):
    categorical_cols = ['Weather', 'Traffic_Level', 'Time_of_Day', 'Vehicle_Type']
    for col in categorical_cols:
        if col in data:
            le = le_dict[col]
            data[col + '_enc'] = le.transform([data[col]])[0]
        else:
            raise KeyError(f"Column '{col}' missing in input data")

    feature_cols = [
        'Distance_km',
        'Preparation_Time_min',
        'Courier_Experience_yrs',
        'Weather_enc',
        'Traffic_Level_enc',
        'Time_of_Day_enc',
        'Vehicle_Type_enc'
    ]
    missing_cols = [col for col in feature_cols if col not in data]
    if missing_cols:
        raise KeyError(f"Missing feature columns in input data: {missing_cols}")

    return np.array([data[col] for col in feature_cols]).reshape(1, -1)

def predict_eta(new_data):
    delivery_service = new_data.get('delivery_service', '').lower()
    vehicle_type = new_data.get('Vehicle_Type', '').lower()

    # Set parcel prep times per rules (vehicle auto-assigned in app.py)
    if delivery_service == 'food delivery':
        new_data['Preparation_Time_min'] = 30
    elif delivery_service == 'amazon services':
        new_data['Preparation_Time_min'] = 360
    elif delivery_service == 'uber':
        new_data['Preparation_Time_min'] = 10

    prep_time_sec = float(new_data['Preparation_Time_min']) * 60

    # Always let model predict travel time, then add prep
    model = joblib.load('module2/best_eta_model.pkl')
    le_dict = joblib.load('module2/labelencoders.pkl')
    input_features = prepare_input(new_data, le_dict)
    travel_time_sec = model.predict(input_features)[0]

    return prep_time_sec + travel_time_sec
import random

def predict_eta(src, dest):
    """
    Dummy ETA calculator: in real case, use model + traffic API
    """
    lat_diff = abs(src['lat'] - dest['lat'])
    lon_diff = abs(src['lng'] - dest['lng'])
    distance = ((lat_diff**2 + lon_diff**2)**0.5) * 111  # km approx
    base_speed = 40  # km/h (assumed avg)
    eta = (distance / base_speed) * 60  # in minutes

    return round(eta + random.randint(-5, 5))  # add noise


if __name__ == "__main__":
    sample = {
        'Weather': 'Clear',
        'Traffic_Level': 'Medium',
        'Time_of_Day': 'Evening',
        'Vehicle_Type': 'Bike',
        'Distance_km': 10.5,
        'Preparation_Time_min': 30,
        'Courier_Experience_yrs': 3,
        'delivery_service': 'Food Delivery'
    }
    prediction = predict_eta(sample)
    print(f"Predicted ETA delivery duration (seconds): {prediction:.2f}")

