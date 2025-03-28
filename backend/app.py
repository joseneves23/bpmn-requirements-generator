from flask import Flask, request, send_file, jsonify
import os
import mimetypes
from flask_cors import CORS
from bpmn_requirement_generator import process_multiple_bpmn_files

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

@app.route('/')
def home():
    return "Backend is running!", 200

@app.route('/upload', methods=['POST'])
def upload_files():
    if 'files' not in request.files:
        return jsonify({"error": "No files provided"}), 400

    files = request.files.getlist('files')
    if len(files) == 0:
        return jsonify({"error": "No selected files"}), 400

    # Verificar se todos os arquivos são .bpmn
    if not all(file.filename.endswith('.bpmn') for file in files):
        return jsonify({"error": "All files must be .bpmn files"}), 400

    # Salvar os arquivos BPMN na pasta de uploads
    file_paths = []
    for file in files:
        file_path = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(file_path)
        file_paths.append(file_path)

    # Chamar a função para processar os arquivos e gerar o Excel
    excel_path = process_multiple_bpmn_files(file_paths, OUTPUT_FOLDER)
    
    if not excel_path:
        return jsonify({"error": "Failed to process the BPMN files"}), 500

    # Retornar o arquivo com o nome correto
    filename = os.path.basename(excel_path)
    return send_file(excel_path, as_attachment=True, download_name=filename)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)