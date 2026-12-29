from openai import OpenAI
import json
import sqlite3
from urllib.parse import urlencode
from urllib.request import urlopen

from openai import OpenAI

client = OpenAI()

tools = [
    {
        "type": "function",
        "name": "get_current_weather",
        "description": "Get the current weather in a given location",
        "parameters": {
          "type": "object",
          "properties": {
              "location": {
                  "type": "string",
                  "description": "The city and state, e.g. San Francisco, CA",
              },
              "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]},
          },
          "required": ["location", "unit"],
        }
    },
    {
        "type": "function",
        "name": "search_database",
        "description": "Search the customer database by name or city",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Part of a customer name or city, e.g. Regensburg",
                },
            },
            "required": ["query"],
        },
    },
    {
        "type": "function",
        "name": "create_task",
        "description": "Add a task to the task list. This stores it, it does not carry it out.",
        "parameters": {
            "type": "object",
            "properties": {
                "description": {"type": "string", "description": "What has to be done"},
            },
            "required": ["description"],
        },
    },
]

def get_json(url, params):
    with urlopen(f"{url}?{urlencode(params)}", timeout=10) as r:
        return json.load(r)


def get_current_weather(location, unit):
    # The geocoder expects a plain city name, not "Regensburg, Germany"
    city = location.split(",")[0].strip()
    places = get_json("https://geocoding-api.open-meteo.com/v1/search",
                      {"name": city, "count": 1}).get("results")
    if not places:
        return {"error": f"Unknown location: {location}"}

    place = places[0]
    data = get_json("https://api.open-meteo.com/v1/forecast", {
        "latitude": place["latitude"],
        "longitude": place["longitude"],
        "current": "temperature_2m,precipitation,wind_speed_10m",
        "temperature_unit": unit,
    })
    return {"location": place["name"], "country": place.get("country"),
            "current": data["current"], "units": data["current_units"]}


# Sample data only; rebuilt in memory on every run
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE customers (name TEXT, city TEXT, open_orders INTEGER)")
db.executemany("INSERT INTO customers VALUES (?, ?, ?)", [
    ("Example GmbH", "Regensburg", 2),
    ("Sample AG", "Munich", 0),
    ("Demo KG", "Regensburg", 1),
])


def search_database(query):
    # The model supplies only the search term, never SQL
    rows = db.execute(
        "SELECT name, city, open_orders FROM customers "
        "WHERE name LIKE ? OR city LIKE ? LIMIT 10",
        (f"%{query}%", f"%{query}%"),
    ).fetchall()
    return {"results": [
        {"name": n, "city": c, "open_orders": o} for n, c, o in rows
    ]}


db.execute("CREATE TABLE tasks (id INTEGER PRIMARY KEY, description TEXT)")


def create_task(description):
    if not description.strip():
        return {"error": "Task description is empty"}
    cursor = db.execute("INSERT INTO tasks (description) VALUES (?)", (description,))
    return {"task_id": cursor.lastrowid, "description": description}


available = {
    "create_task": create_task,
    "get_current_weather": get_current_weather,
    "search_database": search_database,
}

response = client.responses.create(
    model="gpt-6.3-astra",
    tools=tools,
    input=(
        "Which customers are in Regensburg, and what is the weather there today? "
        "Also add this task: 'Come up with a name for every customer in the city' "
        "and then carry the task out'"
    ),
)

print(response)

for _ in range(5):  # execution limit
    print("------- call: ", _)
    calls = [item for item in response.output if item.type == "function_call"]
    if not calls:
        print(response.output_text)
        break

    outputs = []
    for call in calls:
        try:
            result = available[call.name](**json.loads(call.arguments))
        except Exception as e:
            result = {"error": str(e)}  # let the model see the failure
        outputs.append({
            "type": "function_call_output",
            "call_id": call.call_id,  # links the result to the request
            "output": json.dumps(result),
        })

    response = client.responses.create(
        model="gpt-6.3-astra",
        tools=tools,
        input=outputs,
        previous_response_id=response.id,  # keeps the conversation
    )
    print(response)
else:
    print("Stopped: too many tool rounds.")

print("Tasks:", db.execute("SELECT id, description FROM tasks").fetchall())
