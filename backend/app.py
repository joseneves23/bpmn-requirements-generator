from flask import Flask, request, send_file, jsonify
import pandas as pd
import os
import mimetypes
from flask_cors import CORS
from bpmn_requirement_generator import process_multiple_bpmn_files
import zipfile
import io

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
    # Processa os ficheiros e devolve os 3 Excels
    output_paths = process_multiple_bpmn_files(file_paths, OUTPUT_FOLDER)

    print(f"[LOG] Caminhos retornados pela função: {output_paths}", flush=True)

    if not output_paths or not all(os.path.exists(p) for p in output_paths):
        print("[ERROR] Um ou mais ficheiros Excel não foram gerados corretamente.", flush=True)
        return jsonify({"error": "Failed to process BPMN files"}), 500

    #Criar ZIP no disco para teste
    import datetime
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    zip_filename = f"requirements_bundle_{timestamp}.zip"
    zip_path = os.path.join(OUTPUT_FOLDER, zip_filename)

    with zipfile.ZipFile(zip_path, 'w') as zip_file_disk:
        for path in output_paths:
            zip_file_disk.write(path, arcname=os.path.basename(path))

    print(f"[LOG] ZIP criado em disco: {zip_path}", flush=True)

    #Criar ZIP em memória para enviar via HTTP
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w') as zip_file_mem:
        for path in output_paths:
            zip_file_mem.write(path, arcname=os.path.basename(path))

    zip_buffer.seek(0)

    return send_file(
        zip_buffer,
        mimetype='application/zip',
        as_attachment=True,
        download_name='requirements_bundle.zip'
    )

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)