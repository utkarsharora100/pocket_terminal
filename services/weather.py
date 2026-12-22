"""Public Open-Meteo forecasts. No account or personal key is needed."""
import json
from urllib.parse import urlencode
from common import read_json, write_json, request

def fetch(endpoint, params):
    raw,_,_=request(endpoint+"?"+urlencode(params),timeout=12,limit=300_000)
    return json.loads(raw)

def places(city):
    city=city.strip()
    if not city or len(city)>100:raise ValueError("Enter a city or postal code.")
    result=fetch("https://geocoding-api.open-meteo.com/v1/search",{"name":city,"count":8,"language":"en","format":"json"})
    rows=[]
    for place in result.get("results",[]):
        label=", ".join(dict.fromkeys(str(place[k]) for k in ("name","admin1","country") if place.get(k)))
        label=" ".join(label.split())[:120]
        rows.append(f"{place['latitude']},{place['longitude']}\t{label}")
    return "\n".join(rows) or "No matching city."

def condition(code):
    if code==0:return "Clear"
    if code in (1,2):return "Partly cloudy"
    if code==3:return "Cloudy"
    if code in (45,48):return "Fog"
    if code in (51,53,55,56,57):return "Drizzle"
    if code in (61,63,65,66,67,80,81,82):return "Rain"
    if code in (71,73,75,77,85,86):return "Snow"
    if code in (95,96,99):return "Thunderstorm"
    return "Unknown conditions"

def forecast(value=""):
    if not value:
        value=read_json("weather-location.json",{}).get("value","")
        if not value:raise ValueError("Choose City first.")
    coords,label=value.split("\t",1)
    lat,lon=map(float,coords.split(","))
    if not -90<=lat<=90 or not -180<=lon<=180 or not label.strip():raise ValueError("Invalid place.")
    data=fetch("https://api.open-meteo.com/v1/forecast",{"latitude":lat,"longitude":lon,
        "current":"temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m",
        "daily":"temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "timezone":"auto","forecast_days":2})
    c,d=data["current"],data["daily"]
    text=f"{label}\n{c['temperature_2m']:g} C  {condition(c['weather_code'])}\nHumidity {c['relative_humidity_2m']}%  Wind {c['wind_speed_10m']:g} km/h"
    for i,day in enumerate(("Today","Tomorrow")):
        text+=f"\n{day}: {d['temperature_2m_min'][i]:g}-{d['temperature_2m_max'][i]:g} C, rain {d['precipitation_probability_max'][i]}%"
    write_json("weather-location.json",{"value":value})
    return text+"\nSource: Open-Meteo, "+c["time"].replace("T"," ")
