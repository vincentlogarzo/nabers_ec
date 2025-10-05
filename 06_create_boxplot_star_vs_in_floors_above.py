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
COL_HUE = "IN_FLOORS_ABOVE"

def create_plotly_boxplot_custom_grid(csv_filepath): # Function renamed for clarity
    """
    Loads data from a CSV and creates a Plotly Express boxplot.
    X-axis labels are set to appear at every 0.5 interval.
    Vertical grid lines are placed *between* these 0.5 interval tick marks.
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

    for col in essential_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    original_row_count = len(df)
    df.dropna(subset=essential_cols, how='any', inplace=True)
    print(f"Dropped {original_row_count - len(df)} rows due to NaNs in essential columns ({', '.join(essential_cols)}). {len(df)} rows remaining.")

    if df.empty:
        print("No data available for plotting after cleaning essential columns. No plot will be generated.")
        return

    unique_hue_values = df[COL_HUE].nunique()
    print(f"Column '{COL_HUE}' for hue has {unique_hue_values} unique values.")
    if unique_hue_values > 10:
        print(f"Warning: The hue column '{COL_HUE}' has {unique_hue_values} unique values. This might make the legend and plot very busy.")
    
    df[COL_HUE] = df[COL_HUE].astype(str)
    print(f"Converted column '{COL_HUE}' to string type for discrete coloring in Plotly.")

    # --- Calculate positions for custom vertical grid lines ---
    shapes_list = []
    if not df[COL_X].empty:
        actual_min_x = df[COL_X].min()
        actual_max_x = df[COL_X].max()

        # Determine the effective start and end of the main tick range (0.5 intervals)
        start_tick_range_boundary = np.floor(actual_min_x * 2) / 2 
        end_tick_range_boundary = np.ceil(actual_max_x * 2) / 2
        
        # Calculate line positions: these are offset by 0.25 from the main ticks
        # e.g., if main ticks are 1.0, 1.5, 2.0, lines are at 1.25, 1.75
        first_line_pos = start_tick_range_boundary + 0.25
        # The last line should be before or at end_tick_range_boundary - 0.25
        last_line_pos_boundary = end_tick_range_boundary - 0.25 
        
        line_positions = []
        if first_line_pos <= last_line_pos_boundary: # Ensure there's a valid range for lines
             # np.arange's stop is exclusive, so add a small amount or use a trick if last_line_pos_boundary should be included
             line_positions = np.arange(first_line_pos, last_line_pos_boundary + 0.1, 0.5) # +0.1 to ensure last valid pos is included

        print(f"Data range for {COL_X}: [{actual_min_x}, {actual_max_x}]")
        print(f"Effective main tick range for labels: [{start_tick_range_boundary}, {end_tick_range_boundary}]")
        print(f"Calculated vertical line positions (to be drawn between ticks): {line_positions}")

        for x_pos in line_positions:
            shapes_list.append(dict(
                type='line',
                x0=x_pos, y0=0,    # Start x, start y
                x1=x_pos, y1=1,    # End x, end y
                xref='x', yref='paper', # x relative to x-axis, y relative to plot paper area (0 to 1)
                line=dict(
                    color='LightGrey', # Or your preferred color
                    width=1,
                    dash='solid' # Optional: 'solid', 'dash', 'dot', 'longdash', 'dashdot', etc.
                )
            ))
    else:
        print(f"Column '{COL_X}' is empty after cleaning, cannot determine custom grid line positions.")


    # --- Create the Plotly boxplot ---
    print("Creating Plotly boxplot...")
    try:
        fig = px.box(df,
                     x=COL_X,
                     y=COL_Y,
                     color=COL_HUE,
                     title=f'Boxplot of {COL_Y} by {COL_X}<br>Hued by {COL_HUE}',
                     labels={
                         COL_X: COL_X, 
                         COL_Y: COL_Y, 
                         COL_HUE: f"{COL_HUE} (Category)"
                     },
                    )
        
        fig.update_layout(
            width=2000,
            height=1200,
            xaxis_title=COL_X,
            yaxis_title=COL_Y,
            xaxis=dict(
                tickangle=0,
                dtick=0.5,        # Main ticks and labels every 0.5
            ),
            yaxis=dict(
                showgrid=True,    # Keep horizontal grid lines if desired
                dtick=50,        # Main ticks and labels every 100
                gridwidth=1,
                gridcolor='LightGrey' # Color for horizontal grid lines
            ),
            shapes=shapes_list,   # Add custom vertical lines BETWEEN ticks
            legend_title_text=f"{COL_HUE}",
            title_font_size=18,
            margin=dict(l=60, r=60, t=100, b=80)
        )
        
        print("Displaying the interactive plot in your default web browser...")
        fig.show()

    except Exception as e:
        print(f"Error during Plotly plot generation: {e}")


if __name__ == "__main__":
    csv_file = "nabers_star_permutations.csv" 
    # Call the renamed function
    create_plotly_boxplot_custom_grid(csv_file)