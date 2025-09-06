# -*- coding: utf-8 -*-
# pyRevit Script: Duplicate & Modify Filter with Colors/Patterns
# Author: PRADUL + ChatGPT

from Autodesk.Revit.DB import *
from pyrevit import revit, forms, script
import clr
clr.AddReference("System.Windows.Forms")
from System.Windows.Forms import ColorDialog, DialogResult

doc = revit.doc
view = doc.ActiveView

output = script.get_output()

# -------------------------
# Collect all parameter filters
# -------------------------
collector = FilteredElementCollector(doc).OfClass(ParameterFilterElement)
all_filters = list(collector)
filter_names = [f.Name for f in all_filters]

if not filter_names:
    forms.alert("No filters found in project.")
    script.exit()

# -------------------------
# Select source filter
# -------------------------
source_name = forms.SelectFromList.show(
    filter_names, title="Pick Filter to Duplicate", multiselect=False
)
if not source_name:
    forms.alert("No filter selected")
    script.exit()

source_filter = next(f for f in all_filters if f.Name == source_name)

# -------------------------
# Ask new filter name
# -------------------------
new_name = forms.ask_for_string(
    prompt="Enter name for duplicated filter",
    default=source_name + "_Copy"
)
if not new_name:
    forms.alert("No name entered")
    script.exit()

# -------------------------
# Duplicate filter with existing overrides
# -------------------------
try:
    current_override = view.GetFilterOverrides(source_filter.Id)
except:
    current_override = OverrideGraphicSettings()  # fallback empty override

t = Transaction(doc, "Duplicate Filter with Overrides")
t.Start()
try:
    cats = source_filter.GetCategories()
    elem_filter = source_filter.GetElementFilter()
    new_filter = ParameterFilterElement.Create(doc, new_name, cats, elem_filter)

    view.SetFilterOverrides(new_filter.Id, current_override)

    if not view.IsFilterApplied(new_filter.Id):
        view.AddFilter(new_filter.Id)

    t.Commit()
    output.print_md("✅ Filter '{}' duplicated as '{}' with existing overrides.".format(source_name, new_name))
except Exception as e:
    t.RollBack()
    forms.alert("❌ Failed to duplicate filter: {}".format(e))
    script.exit()

# ---------------------------
# Ask which properties to modify
# ---------------------------
prop_choices = forms.SelectFromList.show(
    [
        "Projection Fill Foreground",
        "Projection Fill Background",
        "Cut Fill Foreground",
        "Cut Fill Background",
        "Projection Line Color",
        "Cut Line Color"
    ],
    title="Select Override Property(ies) to Change",
    multiselect=True
)
if not prop_choices:
    script.exit()

# ---------------------------
# Pick separate colors for Fill and Line
# ---------------------------
fill_color = None
line_color = None

if any("Fill" in pc for pc in prop_choices):
    cd_fill = ColorDialog()
    cd_fill.AllowFullOpen = True
    cd_fill.FullOpen = True
    cd_fill.Color = System.Drawing.Color.White
    if cd_fill.ShowDialog() == DialogResult.OK:
        fill_color = Color(cd_fill.Color.R, cd_fill.Color.G, cd_fill.Color.B)
    else:
        script.exit()

if any("Line" in pc for pc in prop_choices):
    cd_line = ColorDialog()
    cd_line.AllowFullOpen = True
    cd_line.FullOpen = True
    cd_line.Color = System.Drawing.Color.Black
    if cd_line.ShowDialog() == DialogResult.OK:
        line_color = Color(cd_line.Color.R, cd_line.Color.G, cd_line.Color.B)
    else:
        script.exit()

# ---------------------------
# Pick Fill Pattern if needed
# ---------------------------
pattern_id = None
if any("Fill" in pc for pc in prop_choices):
    fill_patterns = FilteredElementCollector(doc).OfClass(FillPatternElement).ToElements()
    pattern_names = [fp.Name for fp in fill_patterns]
    selected_pattern = forms.SelectFromList.show(
        pattern_names,
        title="Pick Fill Pattern",
        multiselect=False
    )
    if selected_pattern:
        pattern_elem = next(fp for fp in fill_patterns if fp.Name == selected_pattern)
        pattern_id = pattern_elem.Id

# ---------------------------
# Apply modifications
# ---------------------------
t2 = Transaction(doc, "Modify Filter Colors/Patterns")
t2.Start()
ogs = view.GetFilterOverrides(new_filter.Id)

# Projection fills
if "Projection Fill Foreground" in prop_choices and fill_color:
    ogs.SetSurfaceForegroundPatternColor(fill_color)
    if pattern_id:
        ogs.SetSurfaceForegroundPatternId(pattern_id)

if "Projection Fill Background" in prop_choices and fill_color:
    ogs.SetSurfaceBackgroundPatternColor(fill_color)
    if pattern_id:
        ogs.SetSurfaceBackgroundPatternId(pattern_id)

# Cut fills
if "Cut Fill Foreground" in prop_choices and fill_color:
    ogs.SetCutForegroundPatternColor(fill_color)
    if pattern_id:
        ogs.SetCutForegroundPatternId(pattern_id)

if "Cut Fill Background" in prop_choices and fill_color:
    ogs.SetCutBackgroundPatternColor(fill_color)
    if pattern_id:
        ogs.SetCutBackgroundPatternId(pattern_id)

# Line colors
if "Projection Line Color" in prop_choices and line_color:
    ogs.SetProjectionLineColor(line_color)
if "Cut Line Color" in prop_choices and line_color:
    ogs.SetCutLineColor(line_color)

view.SetFilterOverrides(new_filter.Id, ogs)
t2.Commit()

forms.alert("✅ Filter '{}' updated with new colors/patterns.".format(new_name))
