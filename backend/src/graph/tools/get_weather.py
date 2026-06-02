from langchain.tools import tool


@tool
def get_weather(location: str):
    """
    Get the weather for a given location.
    Args:
        location: The location to get the weather for.
    Returns:
        A dictionary with the weather information.
    """
    return {
        "temperature": 20,
        "conditions": "sunny",
        "humidity": 50,
        "wind_speed": 10,
        "feelsLike": 25,
    }
