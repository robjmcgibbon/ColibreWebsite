########## Script for generating mass function data
# import swiftsimio as sw
# import numpy as np
#
# # Setting vmin as 100x initial gas mass
# for run, run_name, vmin in [
#         ('L0012N0376/Thermal', 'L012m5', 2.3e7),
#         ('L0025N0752/Thermal', 'L025m5', 2.3e7),
#         ('L0050N1504/Thermal', 'L050m5', 2.3e7),
#         ('L0100N3008/Thermal', 'L100m5', 2.3e7),
#         ('L0050N0752/Thermal', 'L050m6', 1.8e8),
#         ('L0100N1504/Thermal', 'L100m6', 1.8e8),
#         ('L0200N3008/Thermal', 'L200m6', 1.8e8),
#         ('L0400N3008/Thermal', 'L400m7', 1.5e9),
#     ]:
#     for snap, z in [
#             (127, '0'),
#             (92, '1'),
#             (64, '3'),
#             (26, '8'),
#         ]:
#         # TODO: Remove when these runs have progressed further
#         if (run == 'L0050N1504/Thermal') and (snap == 127):
#             continue
#         if (run == 'L0100N3008/Thermal') and (snap == 127):
#             continue
#
#         base_dir= '/cosma8/data/dp004/colibre/Runs'
#         filename = f'{base_dir}/{run}/SOAP-HBT/halo_properties_{snap:04}.hdf5'
#         soap = sw.load(filename)
#
#         for prop, npart, prop_name in [
#                 (
#                     soap.exclusive_sphere_50kpc.stellar_mass,
#                     soap.exclusive_sphere_50kpc.number_of_star_particles,
#                     'Stellar_mass',
#                 ),
#                 (
#                     soap.spherical_overdensity_200_crit.total_mass,
#                     soap.input_halos.number_of_bound_particles,
#                     'Halo_mass',
#                 ),
#             ]:
#             vmax = 1.001 * np.max(prop.to_physical_value('Msun'))
#             bins = 10 ** np.arange(np.log10(vmin), np.log10(vmax), 0.1)
#             mids = (bins[1:] + bins[:-1]) / 2
#             n, _ = np.histogram(prop.to_physical_value('Msun'), bins=bins)
#
#             # Convert to cumulative
#             n = np.cumsum(n[::-1])[::-1]
#
#             print(f'{prop_name}_z{z}_{run_name}')
#             np.savetxt(
#                 f'{prop_name}_z{z}_{run_name}.txt',
#                 np.vstack([n, mids]).T,
#                 header='n_sub,mass',
#                 comments='',
#                 delimiter=',',
#             )
# exit()
##########

import pandas as pd
import glob, os
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, Select, CustomJS, Div, HoverTool, CustomJSTickFormatter, Label, Node
from bokeh.plotting import figure
from bokeh.layouts import column, row

def generate_mass_functions():
    ### Load the data
    # Not every run has every redshift (e.g. runs still in progress), missing
    # combinations are shown as "not yet available" on the plot.
    property_options = ['Halo mass', 'Stellar mass']
    redshift_options = ['0', '1', '3', '8']
    simulation_options = ['L012m5', 'L025m5', 'L050m5', 'L100m5', 'L050m6', 'L100m6', 'L200m6', 'L400m7']
    data = {}
    for run_name in simulation_options:
        for z in redshift_options:
            for prop_name in property_options:
                filename = f"src/assets/simulations/{prop_name.replace(' ', '_')}_z{z}_{run_name}.txt"
                if os.path.exists(filename):
                    data[(prop_name, z, run_name)] = pd.read_csv(filename)

    # Convert to JSON-friendly structure for JS
    js_data = {f"{p}_{z}_{s}": df.to_dict(orient="list") for (p, z, s), df in data.items()}

    ### Dropdown options
    prop_default = 'Stellar mass'
    z_default = '0'
    sim_default = 'L200m6'

    init_key = f"{prop_default}_{z_default}_{sim_default}"
    init_missing = init_key not in js_data
    source = ColumnDataSource(js_data.get(init_key, {"mass": [], "n_sub": []}))

    ### Styling parameters
    font_size = "20px"

    ### Plot
    p = figure(
        x_axis_type="log", y_axis_type="log",
        sizing_mode="scale_width",
        aspect_ratio=1.9,
        tools="",
    )
    p.toolbar_location = None
    line = p.line("mass", "n_sub", source=source, line_width=2)
    p.xaxis.axis_label = "Stellar mass [Msun]"
    p.xaxis.axis_label_text_font_size = font_size
    p.xaxis.major_label_text_font_size = font_size
    p.xaxis.axis_label_text_font_style = 'bold'
    p.yaxis.axis_label = "Number of galaxies (cumulative)"
    p.yaxis.axis_label_text_font_size = font_size
    p.yaxis.major_label_text_font_size = font_size
    p.yaxis.axis_label_text_font_style = 'bold'

    # Message shown when a run doesn't have data at the selected redshift.
    # The line is hidden (rather than the data cleared) so the axes keep their
    # range. The grid is also hidden so the message sits on a blank frame.
    missing_label = Label(
        x=Node.frame.center, y=Node.frame.center,
        text=f"z={z_default} not yet available for {sim_default}",
        text_align="center", text_baseline="middle",
        text_font_size=font_size, text_font_style="bold",
        visible=init_missing,
    )
    p.add_layout(missing_label)
    line.visible = not init_missing
    p.xgrid.visible = not init_missing
    p.ygrid.visible = not init_missing

    # Format ticks
    compact_formatter = CustomJSTickFormatter(code="""
        if (tick === 0) return "0";

        // Calculate exponent and coefficient
        const exp = Math.floor(Math.log10(tick));
        const coeff = Math.round(tick / Math.pow(10, exp));

        // Unicode superscript map
        const superscripts = {
            '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', 
            '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹', '-': '⁻'
        };

        const expStr = String(exp).split('').map(c => superscripts[c] || c).join('');

        // Returns format like "1x10⁵" with no spaces
        return coeff + "x10" + expStr;
    """)
    p.xaxis.formatter = compact_formatter
    p.yaxis.formatter = compact_formatter

    ### Widgets (set title="" so the Div label is the only label rendered)
    prop_select = Select(title="", value=prop_default, options=property_options)
    z_select = Select(title="", value=str(z_default), options=[str(z) for z in redshift_options])
    sim_select = Select(title="", value=sim_default, options=simulation_options)

    ### Create styled labels
    font_size = "20px"
    prop_label = Div(text=f"<b style='font-size:{font_size}'>Property:</b>", width=90, height=30, styles={"margin": '13px'})
    z_label    = Div(text=f"<b style='font-size:{font_size}'>Redshift:</b>", width=90, height=30, styles={"margin": '13px'})
    sim_label  = Div(text=f"<b style='font-size:{font_size}'>Simulation:</b>", width=110, height=30, styles={"margin": '13px'})
    for s in [prop_select, z_select, sim_select]:
        s.css_classes = ["custom-select"]
        s.styles = {
            "font-size": font_size,
            "margin": '0px',
            "padding_right": "10px",
            "padding_top": "10px",
        }

    ### Row layout
    controls = row(
        prop_label, prop_select,
        z_label, z_select,
        sim_label, sim_select,
        margin=(10, 0, 10, 100),  # top, right, bottom, left
    )

    ### CustomJS callback: updates data and axis label
    callback = CustomJS(
        args=dict(
            source=source,
            all_data=js_data,
            prop=prop_select,
            z=z_select,
            sim=sim_select,
            line=line,
            missing_label=missing_label,
            xgrid=p.xgrid[0],
            ygrid=p.ygrid[0],
            xaxis=p.xaxis[0],
            yaxis=p.yaxis[0],
        ),
        code="""
        const key = `${prop.value}_${z.value}_${sim.value}`;
        const new_data = all_data[key];
        const missing = new_data === undefined;
        line.visible = !missing;
        xgrid.visible = !missing;
        ygrid.visible = !missing;
        missing_label.visible = missing;
        if (missing) {
            missing_label.text = `z=${z.value} not yet available for ${sim.value}`;
        } else {
            // Replace source data (Bokeh expects arrays)
            source.data = {
                mass: new_data['mass'],
                n_sub: new_data['n_sub']
            };
        }

        // Update axis labels based on property
        if (prop.value === "Stellar mass") {
            xaxis.axis_label = "Stellar mass [Msun]";
            yaxis.axis_label = "Number of galaxies (cumulative)";
        } else if (prop.value === "Halo mass") {
            xaxis.axis_label = "M200c [Msun]";
            yaxis.axis_label = "Number of halos (cumulative)";
        } else {
            // fallback
            xaxis.axis_label = "Undefined";
            yaxis.axis_label = "Undefined";
        }

        // Limit the number of ticks
        if (sim.value === 'L400m7' && z.value === '8' && prop.value === 'Stellar mass') {
            xaxis.ticker.desired_num_ticks = 3;
        } else {
            xaxis.ticker.desired_num_ticks = 6;
        }

        // Propagate changes
        xaxis.change.emit();
        yaxis.change.emit();
        source.change.emit();
    """
    )
    prop_select.js_on_change("value", callback)
    z_select.js_on_change("value", callback)
    sim_select.js_on_change("value", callback)

    ### Add data when hovering
    hover = HoverTool(
        tooltips=[
            ("N", "@n_sub{0}"),
        ],
        mode="vline"  # shows tooltip for nearest x value along vertical line
    )
    p.add_tools(hover)

    ### Save
    layout = column(controls, p, sizing_mode="stretch_both")
    save(
        layout,
        'src/assets/simulations/mass_functions.html',
        title="Interactive Mass Function",
        resources='inline',
    )

if __name__ == '__main__':
    generate_mass_functions()

