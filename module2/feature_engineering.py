import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder
from sklearn.impute import SimpleImputer
import os

def load_and_clean_data(filepath):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    full_path = os.path.join(base_dir, filepath)
    df = pd.read_csv(full_path)
    df = df.dropna(subset=['Delivery_Time_min'])
    print(f"Rows after cleaning: {len(df)}")
    return df

def feature_engineering(df):
    df['delivery_duration'] = df['Delivery_Time_min'] * 60
    categorical_cols = ['Weather', 'Traffic_Level', 'Time_of_Day', 'Vehicle_Type']
    le_dict = {}
    for col in categorical_cols:
        df[col] = df[col].fillna('Unknown')
        le = LabelEncoder()
        df[col + '_enc'] = le.fit_transform(df[col].astype(str))
        le_dict[col] = le

    feature_cols = [
        'Distance_km',
        'Preparation_Time_min',
        'Courier_Experience_yrs',
        'Weather_enc',
        'Traffic_Level_enc',
        'Time_of_Day_enc',
        'Vehicle_Type_enc'
    ]

    imputer = SimpleImputer(strategy='median')
    X = imputer.fit_transform(df[feature_cols])
    y = df['delivery_duration']

    return X, y, le_dict
