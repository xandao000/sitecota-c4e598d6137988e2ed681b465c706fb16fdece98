from flask import Flask, render_template, request, jsonify
import json
import os

app = Flask(__name__)
DATA_FILE = 'data.json'
TEMP_DATA_FILE = DATA_FILE + '.tmp'

# Rota para exibir a interface principal do site
@app.route('/', methods=['GET'])
def index():
    return render_template('index.html')

# Cria o arquivo de dados se ele ainda não existir
def ensure_data_file():
    if not os.path.exists(DATA_FILE):
        write_data({
            'empresas': [],
            'materiais': [],
            'cotacao': [],
            'timestamp': '0'
        })

# Lê o arquivo JSON com sanitização básica
def read_data():
    ensure_data_file()
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as file:
            raw = json.load(file)
    except (json.JSONDecodeError, UnicodeDecodeError):
        # If corrupted, recreate with default
        write_data({
            'empresas': [],
            'materiais': [],
            'cotacao': [],
            'timestamp': '0'
        })
        raw = {
            'empresas': [],
            'materiais': [],
            'cotacao': [],
            'timestamp': '0'
        }

    empresas = [str(value).strip() for value in raw.get('empresas', []) if str(value).strip()]
    materiais = [str(value).strip() for value in raw.get('materiais', []) if str(value).strip()]

    cotacao = []
    for item in raw.get('cotacao', []):
        if not isinstance(item, dict):
            continue
        produto = str(item.get('produto', '')).strip()
        qtd = item.get('qtd', 1)
        try:
            qtd = int(qtd)
        except (TypeError, ValueError, OverflowError):
            try:
                qtd = int(float(qtd))
            except (TypeError, ValueError, OverflowError):
                qtd = 1

        valores = []
        for valor in item.get('valores', []):
            try:
                valor_num = float(valor)
                if valor_num >= 0:
                    valores.append(valor_num)
            except (TypeError, ValueError, OverflowError):
                pass

        if produto or any(v > 0 for v in valores):
            cotacao.append({'produto': produto, 'qtd': qtd, 'valores': valores})

    return {
        'empresas': empresas,
        'materiais': materiais,
        'cotacao': cotacao,
        'timestamp': str(raw.get('timestamp', '0'))
    }

# Grava o arquivo JSON de forma segura
def write_data(data):
    with open(TEMP_DATA_FILE, 'w', encoding='utf-8') as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
    os.replace(TEMP_DATA_FILE, DATA_FILE)

@app.route('/api/data', methods=['GET'])
def api_get_data():
    try:
        return jsonify(read_data())
    except Exception as error:
        return jsonify({'error': str(error)}), 500

@app.route('/api/status', methods=['GET'])
def api_status():
    try:
        data = read_data()
        return jsonify({'ok': True, 'timestamp': data.get('timestamp', '0')})
    except Exception as error:
        return jsonify({'ok': False, 'error': str(error)}), 500

@app.route('/api/data', methods=['POST'])
def api_post_data():
    payload = request.get_json(silent=True) or {}
    validated = {
        'empresas': [str(value).strip() for value in payload.get('empresas', []) if str(value).strip()],
        'materiais': [str(value).strip() for value in payload.get('materiais', []) if str(value).strip()],
        'cotacao': [],
        'timestamp': str(payload.get('timestamp', '0'))
    }

    for item in payload.get('cotacao', []):
        if not isinstance(item, dict):
            continue
        produto = str(item.get('produto', '')).strip()
        qtd = item.get('qtd', 1)
        try:
            qtd = int(qtd)
        except (TypeError, ValueError, OverflowError):
            try:
                qtd = int(float(qtd))
            except (TypeError, ValueError, OverflowError):
                qtd = 1

        valores = []
        for valor in item.get('valores', []):
            try:
                valor_num = float(valor)
                if valor_num >= 0:
                    valores.append(valor_num)
            except (TypeError, ValueError, OverflowError):
                pass

        if produto or any(v > 0 for v in valores):
            validated['cotacao'].append({'produto': produto, 'qtd': qtd, 'valores': valores})

    try:
        write_data(validated)
        return jsonify({'success': True, 'timestamp': validated['timestamp']})
    except Exception as error:
        return jsonify({'success': False, 'error': str(error)}), 500

if __name__ == '__main__':
    app.run(debug=True)
