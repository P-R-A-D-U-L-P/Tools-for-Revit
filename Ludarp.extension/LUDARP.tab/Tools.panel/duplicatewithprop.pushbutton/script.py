# -*- coding: utf-8 -*-
# pyRevit Script: Duplicate Parameter Filter with Editable Categories and Info Display
# Author: PRADUL + ChatGPT

from Autodesk.Revit.DB import *
from pyrevit import revit, forms, script

doc = revit.doc

# -------------------------
# Select target view/template first
# -------------------------
views_and_templates = [v for v in FilteredElementCollector(doc).OfClass(View)]
target_view = forms.SelectFromList.show(
    views_and_templates, name_attr="Name", multiselect=False, title="Pick Target View/Template"
)
if target_view is None:
    forms.alert("No target view/template selected")
    script.exit()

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
if source_name is None:
    forms.alert("No filter selected")
    script.exit()

source_filter = [f for f in all_filters if f.Name == source_name][0]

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
# Ask if user wants to edit categories
# -------------------------
edit_choice = forms.alert(
    "Do you want to edit the filter categories before duplicating?",
    yes=True, no=True
)

# Default: copy same categories
cat_ids = source_filter.GetCategories()  # list of ElementId
elem_filter = source_filter.GetElementFilter()
cats = cat_ids

if edit_choice == 1:  # User wants to edit categories
    cat_objs = [doc.GetElement(cid) for cid in cat_ids if doc.GetElement(cid) is not None]
    category_names = [c.Name for c in cat_objs]

    new_cats = forms.SelectFromList.show(
        category_names,
        title="Edit Categories (select at least one)",
        multiselect=True
    )

    # Handle Cancel or empty selection
    if not new_cats:
        forms.alert("No categories selected, using original categories.")
        cats = cat_ids
    else:
        cats = [c.Id for c in cat_objs if c.Name in new_cats]
        if not cats:
            forms.alert("No valid categories selected, using original categories.")
            cats = cat_ids

# -------------------------
# Show filter info (categories and rules) for reference
# -------------------------
cat_objs = [doc.GetElement(cid) for cid in cats if doc.GetElement(cid) is not None]
category_names = [c.Name for c in cat_objs]

filter_type = type(elem_filter).__name__
info_text = "Filter Type: {}\nCategories: {}".format(filter_type, ", ".join(category_names))

rules_text = ""
if isinstance(elem_filter, ElementParameterFilter):
    rules_list = []
    for rule in elem_filter.GetRules():
        param_name = rule.GetParameter().Definition.Name
        operator = rule.GetOperator()
        value = rule.GetValueAsString()
        rules_list.append("{} {} {}".format(param_name, operator, value))
    rules_text = "\n".join(rules_list)
    if rules_text:
        info_text += "\nRules:\n" + rules_text

forms.alert("Current filter info (rules are read-only):\n\n{}".format(info_text))

# -------------------------
# Get overrides from target view/template
# -------------------------
try:
    current_override = target_view.GetFilterOverrides(source_filter.Id)
except:
    current_override = OverrideGraphicSettings()  # fallback empty

# -------------------------
# Duplicate filter and apply
# -------------------------
t = Transaction(doc, "Duplicate Filter with Overrides")
t.Start()
try:
    # Duplicate filter definition
    new_filter = ParameterFilterElement.Create(doc, new_name, cats, elem_filter)

    # Apply overrides
    target_view.SetFilterOverrides(new_filter.Id, current_override)

    # Add filter to target view/template if not present
    if not target_view.GetFilters().Contains(new_filter.Id):
        target_view.AddFilter(new_filter.Id)

    t.Commit()
    forms.alert("✅ Filter '{}' duplicated as '{}' in '{}'.".format(
        source_name, new_name, target_view.Name))

except Exception:
    t.RollBack()
    forms.alert("❌ Failed to duplicate filter")
