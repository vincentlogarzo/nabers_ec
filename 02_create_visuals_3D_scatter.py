import pandas as pd
import plotly.express as px
import numpy as np

# --- Define the columns we'll use ---
COL_X_AXIS = 'actual_kgCO2e/m2'
COL_Y_AXIS = 'IN_Rated_Area'
COL_Z_AXIS = 'GFA_cp'
COL_FOR_FILTER = 'decimal_star_rating'
COL_FOR_COLOR = 'IN_FLOORS_ABOVE' # New column for coloring

def create_ultra_simple_3d_scatter_plot_with_color(csv_filepath): # Renamed function for clarity
    """
    Loads data (keeps all original columns), creates a very simple 3D scatter plot
    with a filter and color, and shows it. Minimal error handling.
    Rows with NaNs in essential X,Y,Z, Filter, or Color columns are dropped.
    """
    print(f"Attempting to load data from: {csv_filepath}")
    try:
        # df will contain all columns from the CSV
        df = pd.read_csv(csv_filepath)
        print(f"Successfully loaded {len(df)} rows and {len(df.columns)} columns from {csv_filepath}")
    except FileNotFoundError:
        print(f"ERROR: File not found at '{csv_filepath}'. Please check the path.")
        print("Creating a basic dummy CSV for demonstration as file was not found.")
        # Create a minimal dummy CSV if file not found
        dummy_data = {
            COL_X_AXIS: np.random.uniform(10, 200, 50),
            COL_Y_AXIS: np.random.uniform(500, 10000, 50),
            COL_Z_AXIS: np.random.uniform(2000, 50000, 50),
            COL_FOR_FILTER: np.round(np.random.uniform(0.5, 6.0, 50), 1),
            COL_FOR_COLOR: np.random.randint(0, 20, 50), # Dummy data for IN_FLOORS_ABOVE
            'Other_Column1': np.random.choice(['A', 'B', 'C'], 50), # Example of other columns
            'Other_Column2': np.random.rand(50) * 10
        }
        df = pd.DataFrame(dummy_data)
        common_star_ratings = [1.0, 2.5, 3.0, 4.5, 5.0]
        for i, rating in enumerate(common_star_ratings):
            df.loc[i*3:(i*3)+2, COL_FOR_FILTER] = rating
        df.loc[0:4, COL_FOR_COLOR] = 0 # Ensure some specific floor values for dummy
        df.loc[5:9, COL_FOR_COLOR] = 5
        print(f"Basic dummy data created with {len(df.columns)} columns.")
    except Exception as e:
        print(f"ERROR: Could not load or process CSV: {e}")
        return

    # --- Essential Data Preparation ---
    # Define columns essential for plotting, filtering, and coloring
    essential_cols_for_plot = [COL_X_AXIS, COL_Y_AXIS, COL_Z_AXIS, COL_FOR_FILTER, COL_FOR_COLOR]
    
    for col in essential_cols_for_plot:
        if col not in df.columns:
            print(f"ERROR: Essential column '{col}' for plotting/filtering/coloring is missing. Cannot create plot.")
            return
        df[col] = pd.to_numeric(df[col], errors='coerce')
            
    # Drop ROWS if any of these specific essential columns have NaN after conversion
    # This does not remove columns from the DataFrame 'df'
    original_row_count = len(df)
    df.dropna(subset=essential_cols_for_plot, how='any', inplace=True)
    print(f"Dropped {original_row_count - len(df)} rows due to NaNs in essential columns. {len(df)} rows remaining.")


    if df.empty:
        print("No data available for plotting after attempting to clean essential columns.")
        return

    # --- Get unique values for the filter ---
    unique_filter_values = []
    if COL_FOR_FILTER in df.columns and not df[COL_FOR_FILTER].empty:
        unique_filter_values = sorted(df[COL_FOR_FILTER].unique())
    
    if not unique_filter_values:
        print(f"Warning: No unique values found for filter column '{COL_FOR_FILTER}'. Filter dropdown will be empty (except 'All').")

    # --- Create the initial 3D scatter plot with color ---
    # All columns in df are available for hover by default if not specified otherwise,
    # or can be explicitly listed in hover_data if needed.
    fig = px.scatter_3d(
        df,
        x=COL_X_AXIS,
        y=COL_Y_AXIS,
        z=COL_Z_AXIS,
        color=COL_FOR_COLOR, # Apply color based on the new column
        opacity=0.7,
        hover_data=df.columns # Show all columns from the original dataset on hover
    )

    # --- Create buttons for the filter dropdown ---
    buttons = []

    # "All" button
    buttons.append(dict(
        label="All",
        method="update",
        args=[{'x': [df[COL_X_AXIS].tolist()],
               'y': [df[COL_Y_AXIS].tolist()],
               'z': [df[COL_Z_AXIS].tolist()],
               'marker.color': [df[COL_FOR_COLOR].tolist()], # Update color data
               # To make hover data update correctly with all columns for the "All" view:
               'customdata': [df[df.columns].values] # Pass all column data for hover
               }]
    ))

    # Buttons for each unique filter value
    for val in unique_filter_values:
        df_filtered = df[df[COL_FOR_FILTER] == val]
        label_text = f"{val:.1f}" if isinstance(val, (float, np.floating)) and val % 1 != 0 else f"{int(val)}" if isinstance(val, (float, np.floating)) and val % 1 == 0 else str(val)
        
        buttons.append(dict(
            label=label_text,
            method="update",
            args=[{'x': [df_filtered[COL_X_AXIS].tolist()],
                   'y': [df_filtered[COL_Y_AXIS].tolist()],
                   'z': [df_filtered[COL_Z_AXIS].tolist()],
                   'marker.color': [df_filtered[COL_FOR_COLOR].tolist()], # Update color data
                   # To make hover data update correctly with all columns for filtered views:
                   'customdata': [df_filtered[df.columns].values] # Pass all column data for hover
                  }]
        ))

    # --- Update layout with the dropdown and titles ---
    fig.update_layout(
        title_text=f'3D Scatter: {COL_X_AXIS} vs {COL_Y_AXIS} vs {COL_Z_AXIS}<br>Colored by {COL_FOR_COLOR} | Filter by {COL_FOR_FILTER}',
        scene=dict(xaxis_title=COL_X_AXIS, yaxis_title=COL_Y_AXIS, zaxis_title=COL_Z_AXIS),
        legend_title_text=COL_FOR_COLOR, # Title for the color scale legend
        margin=dict(l=10, r=10, b=10, t=100), # Adjusted top margin for longer title
        updatemenus=[dict(
            active=0,
            buttons=buttons,
            direction="down",
            pad={"r": 5, "t": 5}, 
            showactive=True,
            x=0.01,
            xanchor="left",
            y=1.22, # Adjusted y position slightly for longer title
            yanchor="top"
        )]
    )
    
    # Set up hover template to correctly display customdata from all columns
    hovertemplate_parts = [f"<b>{col_name}</b>: %{{customdata[{i}]}}<br>" for i, col_name in enumerate(df.columns)]
    fig.update_traces(hovertemplate="".join(hovertemplate_parts) + "<extra></extra>")


    print("Displaying the plot...")
    fig.show()

# --- Main execution point ---
if __name__ == "__main__":
    csv_file = "nabers_star_permutations.csv"
    create_ultra_simple_3d_scatter_plot_with_color(csv_file)