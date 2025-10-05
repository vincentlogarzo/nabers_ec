import itertools
import pandas as pd
import decimal
import numpy as np

def generate_custom_permutations_dataframe(
    gfa_cp_main_range_params,
    in_rated_area_params,
    in_floors_below_params,
    in_floors_above_params,
    percent_actual_predicted_params, # Can now be a list or a tuple
    c_btype_value=1,
    elligible_status="yes"
):
    """
    Generates a Pandas DataFrame containing every possible permutation of the
    specified variables, based on input range parameters or direct lists, 
    filtering out permutations where GFA_cp > IN_Rated_Area.

    Args:
        gfa_cp_main_range_params (tuple): (start, inclusive_end, step) for GFA_cp.
        in_rated_area_params (tuple): (start, inclusive_end, step) for IN_Rated_Area.
        in_floors_below_params (tuple): (start, inclusive_end, step) for IN_FLOORS_BELOW.
        in_floors_above_params (tuple): (start, inclusive_end, step) for IN_FLOORS_ABOVE.
        percent_actual_predicted_params (list or tuple): 
            - A list of float values for %_Actual/Predicted Upfront.
            - OR a tuple (start, inclusive_end, step) for generating %_Actual/Predicted Upfront.
        c_btype_value (float or int, optional): Value is 1 if non-industrial. Defaults to 1.
        elligible_status (str, optional): Eligibility status ("yes" or other). Defaults to "yes".

    Returns:
        pandas.DataFrame: A DataFrame with valid permutations and calculated columns.
    """

    # --- Helper function to generate integer sequences ---
    def _generate_integer_values(start, inclusive_end, step):
        if not all(isinstance(val, int) for val in [start, inclusive_end, step]):
            raise ValueError("Parameters for integer range (start, inclusive_end, step) must all be integers.")
        if step == 0:
            return [start] if start == inclusive_end else []
        values = []
        current_value = start
        if step > 0:
            if start > inclusive_end: return []
            while current_value <= inclusive_end:
                values.append(current_value)
                current_value += step
        else:  # step < 0
            if start < inclusive_end: return []
            while current_value >= inclusive_end:
                values.append(current_value)
                current_value += step
        return values

    # --- Helper function to generate float sequences precisely using decimal ---
    def _generate_float_values(start, inclusive_end, step):
        # Ensure inputs are numbers for safety, though Decimal handles strings
        if not all(isinstance(val, (int, float)) for val in [start, inclusive_end, step]):
             raise ValueError("Parameters for float range (start, inclusive_end, step) must all be numbers.")
        
        # Handle zero step case
        if float(step) == 0: # Compare as float for robustness
            if abs(float(start) - float(inclusive_end)) < 1e-9: # Check if start and end are effectively the same
                 return [float(start)]
            return [] # If step is 0 and start != end, an empty list is appropriate or an error could be raised

        step_str = str(step) # Used for precision determination
        precision = len(step_str.split('.')[-1]) if '.' in step_str else 0
        
        d_start = decimal.Decimal(str(start))
        d_inclusive_end = decimal.Decimal(str(inclusive_end))
        d_step = decimal.Decimal(str(step))
        
        # Define a small epsilon based on the step's magnitude for robust comparisons
        epsilon_decimal = (d_step.copy_abs() / decimal.Decimal('1000000')) if d_step != 0 else decimal.Decimal('1e-9')

        # Check if the range is valid based on step direction
        if (d_step > 0 and d_start > d_inclusive_end + epsilon_decimal) or \
           (d_step < 0 and d_start < d_inclusive_end - epsilon_decimal):
            return []
        
        # If start and end are very close, return start
        if (d_start - d_inclusive_end).copy_abs() < epsilon_decimal:
            return [round(float(d_start), precision if precision > 0 else 15)] # Ensure rounding if precision found

        num_exact_intervals = (d_inclusive_end - d_start) / d_step
        if num_exact_intervals < -(epsilon_decimal / d_step.copy_abs()): # Check for reverse direction interval
            return []
            
        # Calculate number of points, ensuring it's not negative due to float inaccuracies
        num_points = int(num_exact_intervals.to_integral_value(rounding=decimal.ROUND_FLOOR)) + 1
        if num_points <= 0: 
            return [] 
            
        values = []
        for i in range(num_points):
            current_val_d = d_start + i * d_step
            # Break if current value overshoots the end, considering precision
            if (d_step > 0 and current_val_d > d_inclusive_end + epsilon_decimal) or \
               (d_step < 0 and current_val_d < d_inclusive_end - epsilon_decimal):
                break
            values.append(round(float(current_val_d), precision if precision > 0 else 15)) # Ensure rounding
        return values

    # --- Helper Function to add Predicted Upfront Carbon ---
    def _add_predicted_upfront_carbon(df_calc, c_btype_val, elligible_stat):
        col_name_predicted_carbon = "predicted_upfront_carbon_kg_CO2e " # Note trailing space
        required_cols = ["GFA_cp", "IN_Rated_Area", "IN_FLOORS_BELOW", "IN_FLOORS_ABOVE"]
        for col in required_cols:
            if col not in df_calc.columns:
                raise ValueError(f"Missing required column for carbon calculation: {col}")
        term1_carbon = 73 * df_calc["GFA_cp"]
        term2_carbon_base = 637 * (df_calc["IN_Rated_Area"] - df_calc["GFA_cp"])
        factor_carbon = 0.005 * (df_calc["IN_FLOORS_BELOW"] + 1 + df_calc["IN_FLOORS_ABOVE"]) + 0.914
        carbon_calculation_value = (term1_carbon + term2_carbon_base * c_btype_val) * factor_carbon
        df_calc[col_name_predicted_carbon] = np.where(
            str(elligible_stat).lower() == "yes", carbon_calculation_value, np.nan
        )
        df_calc[col_name_predicted_carbon] = df_calc[col_name_predicted_carbon].astype(float)
        return df_calc

    # --- Helper Function to add Decimal Star Rating (using np.nan) ---
    def _add_decimal_star_rating(df_calc):
        col_pred_carbon = "predicted_upfront_carbon_kg_CO2e " # Note trailing space
        col_star_rating = "decimal_star_rating"
        col_pct_actual = "%_Actual/Predicted Upfront"

        if col_pred_carbon not in df_calc.columns:
            df_calc[col_star_rating] = np.nan
            print(f"Warning: Column '{col_pred_carbon}' missing for star rating. Defaulting to np.nan.")
            df_calc[col_star_rating] = df_calc[col_star_rating].astype(float)
            return df_calc
        if col_pct_actual not in df_calc.columns:
            raise ValueError(f"Missing required column for star rating: {col_pct_actual}")

        star_rating_numeric_calc = 6.6875 - 3.4375 * df_calc[col_pct_actual]
        
        predicted_carbon_is_nan = df_calc[col_pred_carbon].isna()
        predicted_carbon_is_zero = (df_calc[col_pred_carbon] == 0)

        df_calc[col_star_rating] = np.where(
            predicted_carbon_is_nan | predicted_carbon_is_zero,
            np.nan,
            star_rating_numeric_calc
        )
        df_calc[col_star_rating] = df_calc[col_star_rating].astype(float)
        return df_calc

    # --- Helper function to add actual emissions intensity ---
    def _add_actual_emissions_intensity(df_calc):
        pred_carbon_col = 'predicted_upfront_carbon_kg_CO2e ' # Note trailing space
        actual_pred_col = '%_Actual/Predicted Upfront'
        in_rated_area_col = 'IN_Rated_Area'
        intensity_col = 'actual_kgCO2e/m2'

        if pred_carbon_col not in df_calc.columns or actual_pred_col not in df_calc.columns \
           or in_rated_area_col not in df_calc.columns:
            df_calc[intensity_col] = np.nan
            print(f"Warning: One or more required columns missing for intensity calculation. Defaulting to np.nan.")
            df_calc[intensity_col] = df_calc[intensity_col].astype(float)
            return df_calc

        numerator = pd.to_numeric(df_calc[pred_carbon_col], errors='coerce') * pd.to_numeric(df_calc[actual_pred_col], errors='coerce')
        denominator = pd.to_numeric(df_calc[in_rated_area_col], errors='coerce')

        df_calc[intensity_col] = np.nan  # Initialize with np.nan

        valid_mask = numerator.notna() & denominator.notna() & (denominator != 0)
        
        df_calc.loc[valid_mask, intensity_col] = numerator[valid_mask] / denominator[valid_mask]
        df_calc[intensity_col] = df_calc[intensity_col].astype(float)
        return df_calc

    # --- Generate value lists for each variable ---
    gfa_cp_list = _generate_integer_values(*gfa_cp_main_range_params)
    in_rated_area_list = _generate_integer_values(*in_rated_area_params)
    in_floors_below_list = _generate_integer_values(*in_floors_below_params)
    in_floors_above_list = _generate_integer_values(*in_floors_above_params)
    
    # MODIFICATION HERE:
    if isinstance(percent_actual_predicted_params, list):
        percent_list = [float(p) for p in percent_actual_predicted_params] # Ensure elements are floats
    elif isinstance(percent_actual_predicted_params, tuple) and len(percent_actual_predicted_params) == 3:
        percent_list = _generate_float_values(*percent_actual_predicted_params)
    else:
        raise ValueError("percent_actual_predicted_params must be a list of values or a tuple (start, inclusive_end, step)")

    column_names = [
        "GFA_cp", "IN_Rated_Area", "IN_FLOORS_BELOW", 
        "IN_FLOORS_ABOVE", "%_Actual/Predicted Upfront"
    ]

    all_unfiltered_permutations_iterator = itertools.product(
        gfa_cp_list, in_rated_area_list, in_floors_below_list,
        in_floors_above_list, percent_list
    )

    valid_permutations_iterator = (
        p for p in all_unfiltered_permutations_iterator 
        if (p[0] < p[1]) and not (p[0] == 0 and p[2] > 0)
    )

    df = pd.DataFrame(list(valid_permutations_iterator), columns=column_names)

    if df.empty:
        print("DataFrame is empty after permutation filtering. No calculations to perform.")
        df["predicted_upfront_carbon_kg_CO2e "] = pd.Series(dtype=float) # Note trailing space
        df["decimal_star_rating"] = pd.Series(dtype=float)
        df["actual_kgCO2e/m2"] = pd.Series(dtype=float)
    else:
        print(f"DataFrame with {len(df)} valid permutations generated. Proceeding with calculations...")
        try:
            df = _add_predicted_upfront_carbon(df, c_btype_value, elligible_status)
            df = _add_decimal_star_rating(df)
            df = _add_actual_emissions_intensity(df)

            # Using Series.round()
            df['decimal_star_rating'] = df['decimal_star_rating'].round(2)
            df['actual_kgCO2e/m2'] = df['actual_kgCO2e/m2'].round(0)
            df['ratio_cp_to_gfa'] = df['GFA_cp'] / df['IN_Rated_Area']
            df['pct_gfa_cp_to_gfa'] = (df['ratio_cp_to_gfa'] * 100).round(0).astype(int)
            
            print("\n--- DataFrame after adding calculated columns ---")
            df.info()
        except ValueError as ve:
            print(f"\nValueError during column calculation: {ve}")
        except Exception as e_calc:
            print(f"\nAn unexpected error occurred during column calculation: {e_calc}")
    
    return df

def main():
    # Using the new list format for percent_actual_predicted_params
    percent_actual_predicted_direct_list = [
        1.6545,  1.5091 , 1.3636 , 1.2182,  1.0727 , 0.9273 , 0.7818 , 0.6364 , 0.4909 , 0.3455 , 0.2000 
        ]

            
    df_result = generate_custom_permutations_dataframe(
        gfa_cp_main_range_params    =(0, 5000, 1000), # Example: start, end, step
        in_rated_area_params        =(1000, 25000, 2000), # Example: start, end, step
        in_floors_below_params      =(0, 5, 1),        # Example: start, end, step
        in_floors_above_params      =(1, 10, 1),       # Example: start, end, step
        percent_actual_predicted_params=percent_actual_predicted_direct_list, # Using the direct list
        c_btype_value               =1,
        elligible_status            ="yes"
    )

    if not df_result.empty:
        # Ensure the output directory exists or use a path you have write access to.
        # For example, writing to the same directory as the script:
        output_csv_path = "nabers_star_permutations.csv" 
        # output_csv_path = r"C:\VE Projects\! - code\NABERS embodied carbon\nabers_star_permutations.csv" # Original path
        try:
            df_result.to_csv(output_csv_path, index=False)
            print(f"\nDataFrame successfully written to: {output_csv_path}")
        except Exception as e_csv:
            print(f"\nError writing DataFrame to CSV: {e_csv}. Check path and permissions.")
            print(f"Attempted path: {output_csv_path}")
    else:
        print("DataFrame is empty, not writing to CSV.")

if __name__ == "__main__":
    main()