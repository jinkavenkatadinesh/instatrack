import os
from feature_engineering import load_and_clean_data, feature_engineering
import joblib
from sklearn.model_selection import train_test_split, RandomizedSearchCV
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import numpy as np
import pandas as pd

def add_gaussian_noise(X, y, noise_level_features=0.01, noise_level_target=0.05):
    noise_matrix = np.random.normal(0, noise_level_features, X.shape)
    X_noisy = X + noise_matrix
    y_noisy = y + np.random.normal(0, noise_level_target, size=y.shape)
    return X_noisy, y_noisy

def create_eta_classes(y, bins=[0, 500, 1000, 2000, 4000, np.inf]):
    y_classes = pd.cut(y, bins=bins, labels=False)
    return y_classes

def train_and_tune_models(data_path, model_save_path='models'):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    print("Base directory:", base_dir)

    df = load_and_clean_data(data_path)
    if len(df) > 10000:
        df = df.sample(n=10000, random_state=42)

    X, y, le_dict = feature_engineering(df)
    print("Label encoders keys:", list(le_dict.keys()))

    X_noisy, y_noisy = add_gaussian_noise(X, y)

    X_train, X_test, y_train, y_test = train_test_split(X_noisy, y_noisy, test_size=0.2, random_state=42)

    rf_param_grid = {'n_estimators': [50, 100], 'max_depth': [10, None]}
    gb_param_grid = {'n_estimators': [50, 100], 'learning_rate': [0.1], 'max_depth': [3]}

    rf = RandomForestRegressor(random_state=42, n_jobs=1)  # n_jobs=1 for Windows compatibility
    rf_search = RandomizedSearchCV(rf, rf_param_grid, n_iter=2, cv=2,
                                  scoring='neg_mean_absolute_error', random_state=42, n_jobs=1)
    rf_search.fit(X_train, y_train)
    best_rf = rf_search.best_estimator_

    gb = GradientBoostingRegressor(random_state=42)
    gb_search = RandomizedSearchCV(gb, gb_param_grid, n_iter=2, cv=2,
                                  scoring='neg_mean_absolute_error', random_state=42, n_jobs=1)
    gb_search.fit(X_train, y_train)
    best_gb = gb_search.best_estimator_

    models = {'Random Forest': best_rf, 'Gradient Boosting': best_gb}
    results = {}

    bins = [0, 500, 1000, 2000, 4000, np.inf]

    for name, model in models.items():
        y_pred = model.predict(X_test)
        mae = mean_absolute_error(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        r2 = r2_score(y_test, y_pred)

        y_test_classes = create_eta_classes(y_test, bins=bins)
        y_pred_classes = create_eta_classes(y_pred, bins=bins)

        accuracy = accuracy_score(y_test_classes, y_pred_classes)
        precision = precision_score(y_test_classes, y_pred_classes, average='weighted', zero_division=0)
        recall = recall_score(y_test_classes, y_pred_classes, average='weighted', zero_division=0)
        f1 = f1_score(y_test_classes, y_pred_classes, average='weighted', zero_division=0)

        results[name] = {
            'MAE': mae,
            'RMSE': rmse,
            'R2': r2,
            'Accuracy': accuracy,
            'Precision': precision,
            'Recall': recall,
            'F1': f1
        }

    best_model_name = min(results, key=lambda k: results[k]['MAE'])
    best_model = models[best_model_name]

    print("Model comparison results:")
    for name, metrics in results.items():
        print(f"{name}: MAE={metrics['MAE']:.2f}, RMSE={metrics['RMSE']:.2f}, R2={metrics['R2']:.3f}")
        print(f"        Accuracy={metrics['Accuracy']:.3f}, Precision={metrics['Precision']:.3f}, Recall={metrics['Recall']:.3f}, F1={metrics['F1']:.3f}")

    print(f"\nSelected best model: {best_model_name}")

    save_path = os.path.abspath(os.path.join(base_dir, model_save_path))
    print(f"Saving files to: {save_path}")
    os.makedirs(save_path, exist_ok=True)

    try:
        dummy_path = os.path.join(save_path, "test_dummy.pkl")
        joblib.dump({"test": 1}, dummy_path)
        if os.path.exists(dummy_path):
            print("Dummy pickle file created successfully.")
            os.remove(dummy_path)

        joblib.dump(best_model, os.path.join(save_path, "best_eta_model.pkl"))
        print("Saved model to best_eta_model.pkl")

        joblib.dump(le_dict, os.path.join(save_path, "labelencoders.pkl"))
        print("Saved label encoders to labelencoders.pkl")

    except Exception as e:
        print(f"Exception during saving pickle files: {e}")

if __name__ == "__main__":
    train_and_tune_models('data/Food_Delivery_Times_synthetic.csv', model_save_path='.')
