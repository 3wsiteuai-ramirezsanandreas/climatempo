from flask import Flask, render_template, request, jsonify
import requests

app = Flask(__name__)

# Mapeamento dos códigos meteorológicos WMO (World Meteorological Organization)
WMO_CODES = {
    0: ("Céu limpo", "☀️"),
    1: ("Predominantemente limpo", "🌤️"),
    2: ("Parcialmente nublado", "⛅"),
    3: ("Nublado", "☁️"),
    45: ("Nevoeiro", "🌫️"),
    48: ("Nevoeiro com geada", "🌫️"),
    51: ("Garoa leve", "🌦️"),
    53: ("Garoa moderada", "🌦️"),
    55: ("Garoa intensa", "🌧️"),
    61: ("Chuva leve", "🌧️"),
    63: ("Chuva moderada", "🌧️"),
    65: ("Chuva forte", "⛈️"),
    71: ("Neve leve", "🌨️"),
    73: ("Neve moderada", "🌨️"),
    75: ("Neve forte", "❄️"),
    80: ("Pancadas de chuva leves", "🌦️"),
    81: ("Pancadas de chuva moderadas", "🌧️"),
    82: ("Pancadas de chuva violentas", "⛈️"),
    95: ("Trovoada", "⛈️"),
    96: ("Trovoada com granizo leve", "⛈️"),
    99: ("Trovoada com granizo forte", "⛈️"),
}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/clima", methods=["GET"])
def obter_clima():
    cidade = request.args.get("cidade", "").strip()
    if not cidade:
        return jsonify({"erro": "Informe o nome de uma cidade."}), 400

    try:
        # 1. Geocodificação: converter nome da cidade em latitude/longitude
        geo_url = "https://geocoding-api.open-meteo.com/v1/search"
        geo_params = {
            "name": cidade,
            "count": 1,
            "language": "pt",
            "format": "json"
        }
        geo_resp = requests.get(geo_url, params=geo_params, timeout=10)
        geo_resp.raise_for_status()
        geo_data = geo_resp.json()

        if not geo_data.get("results"):
            return jsonify({"erro": f"Cidade '{cidade}' não encontrada."}), 404

        local = geo_data["results"][0]
        lat = local["latitude"]
        lon = local["longitude"]
        nome_formatado = f"{local['name']}, {local.get('admin1', '')} - {local.get('country', '')}".replace(",  -", " -")

        # 2. Previsão do Tempo em Tempo Real + Próximos dias
        weather_url = "https://api.open-meteo.com/v1/forecast"
        weather_params = {
            "latitude": lat,
            "longitude": lon,
            "current": [
                "temperature_2m",
                "relative_humidity_2m",
                "apparent_temperature",
                "precipitation",
                "weather_code",
                "wind_speed_10m"
            ],
            "daily": [
                "weather_code",
                "temperature_2m_max",
                "temperature_2m_min",
                "precipitation_probability_max"
            ],
            "timezone": "auto",
            "forecast_days": 6
        }
        weather_resp = requests.get(weather_url, params=weather_params, timeout=10)
        weather_resp.raise_for_status()
        weather_data = weather_resp.json()

        atual = weather_data["current"]
        diario = weather_data["daily"]

        codigo_atual = atual["weather_code"]
        desc_atual, icone_atual = WMO_CODES.get(codigo_atual, ("Condição variada", "🌡️"))

        previsao_dias = []
        # Começa do índice 1 (amanhã) até o índice 5
        for i in range(1, len(diario["time"])):
            cod = diario["weather_code"][i]
            desc, icone = WMO_CODES.get(cod, ("Variado", "🌡️"))
            previsao_dias.append({
                "data": diario["time"][i],
                "temp_max": round(diario["temperature_2m_max"][i]),
                "temp_min": round(diario["temperature_2m_min"][i]),
                "prob_chuva": diario["precipitation_probability_max"][i],
                "descricao": desc,
                "icone": icone
            })

        return jsonify({
            "local": nome_formatado,
            "coordenadas": {"lat": lat, "lon": lon},
            "atual": {
                "temperatura": round(atual["temperature_2m"], 1),
                "sensacao": round(atual["apparent_temperature"], 1),
                "umidade": atual["relative_humidity_2m"],
                "vento": atual["wind_speed_10m"],
                "precipitacao": atual["precipitation"],
                "descricao": desc_atual,
                "icone": icone_atual,
                "horario": atual["time"]
            },
            "previsao": previsao_dias
        })

    except requests.exceptions.RequestException as e:
        return jsonify({"erro": f"Falha na comunicação com o serviço meteorológico: {str(e)}"}), 502

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)