"""Translate website fields to the same settings/credential commands as LVGL."""
from configuration import FIELDS,KEYS

def decode(form):
    changes={}
    secrets={}
    for key in FIELDS:
        if key in form:changes[key]=form[key]
    for key in KEYS:
        value=form.get(key,"").strip()
        clear=form.get("clear_"+key)=="yes"
        if value and clear:raise ValueError("Choose replacement or removal, not both.")
        if clear:secrets[key]=None
        elif value:secrets[key]=value
    return changes,secrets
