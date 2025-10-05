import pandas as pd
import plotly.express as px
import numpy as np

"""
Conclusions:
GFA_cp has a strong linear decrease with increasing star rataing. There is an outlier for 0 GFA_cp, it does appear to be built into the rating system. E.g. if you have a carpark, the stringency on your actual emissions intensity increases as the carpark area increases. 

"""

import pandas as pd
import plotly.express as px
import numpy as np

# Define column names
COL_X = "decimal_star_rating"
COL_Y = "actual_kgCO2e/m2"
COL_HUE = "GFA_cp" # GFA_cp is used for coloring the boxes
COL_AREA_FILTER = "IN_Rated_Area" # New filter for this column

def create_plotly_boxplot_with_discrete_area_filter(csv_filepath): # Updated function name
    """
    Loads data from a CSV and creates a Plotly Express boxplot.
    COL_HUE ("GFA_cp") determines the color of the boxes.
    A dropdown filter is added for discrete, unique values of IN_Rated_Area.
    X-axis labels are at every 0.5 interval with custom vertical grid lines between them.
    """
    print(f"--- Starting plot generation for {csv_filepath} ---")
    print(f"X-axis: {COL_X}, Y-axis: {COL_Y}, Hue (Color): {COL_HUE}, New Filter on unique values of: {COL_AREA_FILTER}")
    try:
        df_original = pd.read_csv(csv_filepath)
        print(f"Successfully loaded {len(df_original)} rows and {len(df_original.columns)} columns.")
    except FileNotFoundError:
        print(f"ERROR: File not found: '{csv_filepath}'.")
        return
    except Exception as e:
        print(f"ERROR: Loading CSV failed: {e}")
        return

    df = df_original.copy() # Work with a copy

    # --- Essential Data Preparation ---
    essential_cols = list(set([COL_X, COL_Y, COL_HUE, COL_AREA_FILTER]))
    missing_cols = [col for col in essential_cols if col not in df.columns]
    if missing_cols:
        print(f"ERROR: Essential columns missing: {missing_cols}.")
        return

    print(f"Converting essential columns to numeric: {essential_cols}")
    for col in essential_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Drop NaNs for columns directly used in the plot aesthetics AND the filter column
    # NaNs in COL_AREA_FILTER would prevent them from appearing as a filter option or matching
    plot_and_filter_cols = [COL_X, COL_Y, COL_HUE, COL_AREA_FILTER]
    original_row_count = len(df)
    df.dropna(subset=plot_and_filter_cols, how='any', inplace=True)
    print(f"Dropped {original_row_count - len(df)} rows due to NaNs in {plot_and_filter_cols}. {len(df)} rows remaining for plot.")

    if df.empty:
        print("No data for plotting after cleaning essential plot and filter columns.")
        return

    # Hue column (GFA_cp) processing
    unique_hue_values_count = df[COL_HUE].nunique()
    print(f"Column '{COL_HUE}' (GFA_cp) for hue has {unique_hue_values_count} unique values.")
    if unique_hue_values_count > 25:
        print(f"Warning: Hue column '{COL_HUE}' has many unique values ({unique_hue_values_count}). Legend might be large.")
    
    df[COL_HUE] = df[COL_HUE].astype(str) # GFA_cp (hue) converted to string for discrete colors
    print(f"Converted column '{COL_HUE}' to string for discrete coloring.")
    df[COL_X] = pd.to_numeric(df[COL_X], errors='coerce') # Ensure COL_X is numeric
    df.dropna(subset=[COL_X], inplace=True) # Critical for range calculation

    # --- Get unique sorted values for the IN_Rated_Area filter ---
    unique_area_filter_values = []
    if COL_AREA_FILTER in df.columns:
        unique_area_filter_values = sorted(df[COL_AREA_FILTER].dropna().unique())
        print(f"Found {len(unique_area_filter_values)} unique values for the '{COL_AREA_FILTER}' filter.")
        if len(unique_area_filter_values) > 20: # Threshold for "too many" options in a dropdown
            print(f"Warning: Filter column '{COL_AREA_FILTER}' has many unique values ({len(unique_area_filter_values)}). Dropdown may be long.")
        elif not unique_area_filter_values:
            print(f"Warning: No unique, non-NaN values found for '{COL_AREA_FILTER}'. Filter will not be effective.")
    else:
        print(f"Warning: Filter column '{COL_AREA_FILTER}' not found. Filter will not be added.")


    # --- Calculate positions for custom vertical grid lines ---
    shapes_list = []
    if not df[COL_X].empty:
        actual_min_x = df[COL_X].min()
        actual_max_x = df[COL_X].max()
        start_tick_range_boundary = np.floor(actual_min_x * 2) / 2 
        end_tick_range_boundary = np.ceil(actual_max_x * 2) / 2
        first_line_pos = start_tick_range_boundary + 0.25
        last_line_boundary = end_tick_range_boundary - 0.25 
        
        static_line_positions = []
        if first_line_pos <= last_line_boundary:
             static_line_positions = np.arange(first_line_pos, last_line_boundary + 0.1, 0.5)

        for x_pos in static_line_positions:
            shapes_list.append(dict(type='line',x0=x_pos,y0=0,x1=x_pos,y1=1,xref='x',yref='paper',
                                    line=dict(color='LightGrey',width=1,dash='solid')))
        print(f"Static vertical grid lines calculated for {COL_X} range [{actual_min_x:.2f}-{actual_max_x:.2f}]: {static_line_positions}")
    else:
         print(f"Column '{COL_X}' empty after cleaning, no custom grid lines calculated.")


    # --- Create the initial Plotly boxplot ---
    initial_plot_title = f'Boxplot of {COL_Y} by {COL_X}<br>Hued by {COL_HUE} (All {COL_AREA_FILTER})'
    print("Creating initial Plotly boxplot...")
    fig = px.box(df, x=COL_X, y=COL_Y, color=COL_HUE, title=initial_plot_title,
                 labels={COL_X: COL_X, COL_Y: COL_Y, COL_HUE: f"{COL_HUE} (Value)"})
    
    # --- Prepare dropdown menu for discrete IN_Rated_Area filter ---
    updatemenus_list = []
    if unique_area_filter_values: # Only add menu if there are values to filter by
        area_filter_buttons = []
        
        # "All IN_Rated_Area" button
        x_data_all_areas = []
        y_data_all_areas = []
        for trace_obj_template in fig.data: 
            hue_category_for_trace = trace_obj_template.name
            df_for_trace_all_areas = df[df[COL_HUE] == hue_category_for_trace]
            x_data_all_areas.append(df_for_trace_all_areas[COL_X].tolist())
            y_data_all_areas.append(df_for_trace_all_areas[COL_Y].tolist())

        area_filter_buttons.append(dict(
            method='update',
            label=f'All {COL_AREA_FILTER}',
            args=[{'x': x_data_all_areas, 'y': y_data_all_areas},
                  {'title.text': initial_plot_title}]
        ))

        # Buttons for each unique IN_Rated_Area value
        for area_val in unique_area_filter_values:
            # Filter the main dataframe for this specific IN_Rated_Area value
            df_filtered_by_area_val = df[df[COL_AREA_FILTER] == area_val]
            
            x_traces_for_this_area_val = []
            y_traces_for_this_area_val = []
            
            for trace_obj_template in fig.data:
                hue_category_for_trace = trace_obj_template.name
                df_trace_data = df_filtered_by_area_val[df_filtered_by_area_val[COL_HUE] == hue_category_for_trace]
                
                x_traces_for_this_area_val.append(df_trace_data[COL_X].tolist())
                y_traces_for_this_area_val.append(df_trace_data[COL_Y].tolist())
            
            # Format area_val for display if it's float (e.g. 1000.0 -> 1000)
            label_area_val = f"{area_val:.0f}" if isinstance(area_val, float) and area_val.is_integer() else str(area_val)
            new_title_suffix = f'{COL_AREA_FILTER}: {label_area_val}'
            area_filter_buttons.append(dict(
                method='update',
                label=label_area_val, # Dropdown label is the unique area value
                args=[{'x': x_traces_for_this_area_val, 'y': y_traces_for_this_area_val},
                      {'title.text': f'Boxplot of {COL_Y} by {COL_X}<br>Hued by {COL_HUE} ({new_title_suffix})'}]
            ))
        
        updatemenus_list.append(dict(
            buttons=area_filter_buttons,
            direction="down", showactive=True,
            x=0.01, xanchor="left", y=1.15, yanchor="top",
            pad={"r": 10, "t": 10},
            name=f'{COL_AREA_FILTER} Filter' 
        ))
    else:
        print(f"No effective unique values found for '{COL_AREA_FILTER}' to create a filter dropdown.")


    # --- Final Layout Configuration ---
    fig.update_layout(
        width=2000, height=1200,
        xaxis_title=COL_X, yaxis_title=COL_Y,
        xaxis=dict(
            tickangle=0, 
            dtick=0.5,        
            showgrid=False, 
            autorange=True 
        ),
        yaxis=dict(
            showgrid=True,    
            dtick=50, 
            gridwidth=1,
            gridcolor='LightGrey',
            autorange=True
        ),
        shapes=shapes_list,
        legend_title_text=f"{COL_HUE} (GFA_cp)",
        title_font_size=18,
        margin=dict(l=60, r=60, t=120, b=80),
        updatemenus=updatemenus_list
    )
    
    print("Displaying the interactive plot...")
    fig.show()


if __name__ == "__main__":
    csv_file = "nabers_star_permutations.csv" 
    create_plotly_boxplot_with_discrete_area_filter(csv_file)