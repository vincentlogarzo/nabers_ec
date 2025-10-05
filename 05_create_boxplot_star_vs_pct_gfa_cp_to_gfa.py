import pandas as pd
import plotly.express as px
import numpy as np

"""
Conclusions:
In_FLOORS_ABOVE has a small linear effect to increaste the actual emissions intensisty with increasing number of floors. Therefore this variable is not important for consideration.

"""

# Define column names
COL_X = "decimal_star_rating"
COL_Y = "actual_kgCO2e/m2"
COL_HUE = "pct_gfa_cp_to_gfa" # This column needs to be numeric and its legend sorted

def create_plotly_boxplot_custom_grid(csv_filepath):
    """
    Loads data from a CSV and creates a Plotly Express boxplot.
    X-axis labels are set to appear at every 0.5 interval.
    Vertical grid lines are placed *between* these 0.5 interval tick marks.
    The hue column (pct_gfa_cp_to_gfa) legend is explicitly sorted numerically.
    """
    print(f"Attempting to load data from: {csv_filepath}")
    try:
        df = pd.read_csv(csv_filepath)
        print(f"Successfully loaded {len(df)} rows and {len(df.columns)} columns from {csv_filepath}")
    except FileNotFoundError:
        print(f"ERROR: File not found at '{csv_filepath}'. Please check the path. No plot will be generated.")
        return
    except Exception as e:
        print(f"ERROR: Could not load or process CSV: {e}. No plot will be generated.")
        return

    # --- Essential Data Preparation ---
    essential_cols = [COL_X, COL_Y, COL_HUE]
    missing_cols = [col for col in essential_cols if col not in df.columns]
    if missing_cols:
        print(f"ERROR: Essential columns {missing_cols} for plotting are missing from the CSV. Cannot create plot.")
        return

    print(f"Converting essential columns to numeric: {essential_cols}")
    for col in essential_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    original_row_count = len(df)
    df.dropna(subset=essential_cols, how='any', inplace=True)
    print(f"Dropped {original_row_count - len(df)} rows due to NaNs in essential columns ({', '.join(essential_cols)}). {len(df)} rows remaining.")

    if df.empty:
        print("No data available for plotting after cleaning essential columns. No plot will be generated.")
        return

    # COL_HUE (pct_gfa_cp_to_gfa) is now numeric and cleaned of NaNs.
    # We do NOT convert it to string here, to allow for numerical sorting via category_orders.
    unique_hue_values_count = df[COL_HUE].nunique()
    print(f"Column '{COL_HUE}' for hue has {unique_hue_values_count} unique numeric values.")
    if unique_hue_values_count > 25:
        print(f"Warning: The hue column '{COL_HUE}' has {unique_hue_values_count} unique values. This might make the legend very busy or impact performance.")
    
    # --- Get sorted unique numeric values for COL_HUE to enforce legend order ---
    sorted_hue_categories = []
    if not df[COL_HUE].empty:
        sorted_hue_categories = sorted(df[COL_HUE].unique())
        print(f"Categories for '{COL_HUE}' legend will be ordered as: {sorted_hue_categories}")
    else:
        # This case should ideally not be reached if df is not empty and COL_HUE is in essential_cols
        print(f"Warning: Column '{COL_HUE}' is empty after cleaning, legend may not be as expected.")


    # --- Calculate positions for custom vertical grid lines ---
    shapes_list = []
    # Ensure COL_X is numeric and cleaned for min/max operations
    df[COL_X] = pd.to_numeric(df[COL_X], errors='coerce')
    df.dropna(subset=[COL_X], inplace=True)

    if not df[COL_X].empty:
        actual_min_x = df[COL_X].min()
        actual_max_x = df[COL_X].max()

        start_tick_range_boundary = np.floor(actual_min_x * 2) / 2 
        end_tick_range_boundary = np.ceil(actual_max_x * 2) / 2
        first_line_pos = start_tick_range_boundary + 0.25
        last_line_pos_boundary = end_tick_range_boundary - 0.25 
        
        line_positions = []
        if first_line_pos <= last_line_pos_boundary:
             line_positions = np.arange(first_line_pos, last_line_pos_boundary + 0.1, 0.5)

        print(f"Data range for {COL_X}: [{actual_min_x:.2f}, {actual_max_x:.2f}]") # Added formatting
        print(f"Effective main tick range for labels: [{start_tick_range_boundary:.2f}, {end_tick_range_boundary:.2f}]") # Added formatting
        print(f"Calculated vertical line positions (between ticks): {line_positions}")

        for x_pos in line_positions:
            shapes_list.append(dict(
                type='line', x0=x_pos, y0=0, x1=x_pos, y1=1, xref='x', yref='paper',
                line=dict(color='LightGrey', width=1, dash='solid')
            ))
    if not shapes_list:
        print(f"Column '{COL_X}' might be empty or have a very narrow range after cleaning; no custom grid line positions determined.")


    # --- Create the Plotly boxplot ---
    print("Creating Plotly boxplot...")
    try:
        fig = px.box(df,
                     x=COL_X,
                     y=COL_Y,
                     color=COL_HUE, # COL_HUE is numeric
                     title=f'Boxplot of {COL_Y} by {COL_X}<br>Hued by {COL_HUE}',
                     labels={
                         COL_X: COL_X, 
                         COL_Y: COL_Y, 
                         COL_HUE: f"{COL_HUE} (Value)" 
                     },
                     category_orders={COL_HUE: sorted_hue_categories} # Explicitly set legend order
                    )
        
        fig.update_layout(
            width=2000,
            height=1200,
            xaxis_title=COL_X,
            yaxis_title=COL_Y,
            xaxis=dict(
                tickangle=0,
                dtick=0.5,
                # showgrid=False, # Set to False if you ONLY want custom shapes as vertical lines
            ),
            yaxis=dict(
                showgrid=True, 
                dtick=50, 
                gridwidth=1,
                gridcolor='LightGrey'
            ),
            shapes=shapes_list, 
            legend_title_text=f"{COL_HUE}",
            title_font_size=18,
            margin=dict(l=60, r=60, t=100, b=80)
        )
        
        print("Displaying the interactive plot in your default web browser...")
        fig.show()

    except Exception as e:
        print(f"Error during Plotly plot generation: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    csv_file = "nabers_star_permutations.csv" 
    create_plotly_boxplot_custom_grid(csv_file)