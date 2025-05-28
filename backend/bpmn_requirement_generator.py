import xml.etree.ElementTree as ET
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font
import os
import spacy

nlp = spacy.load("en_core_web_md")

def extract_all_activities_info(file_path):
    # Esta função permanece a mesma do código 
    tree = ET.parse(file_path)
    root = tree.getroot()
    namespace = {'bpmn': 'http://www.omg.org/spec/BPMN/20100524/MODEL'}

    activities_info = []

    # Encontrar todas as tarefas no BPMN
    tasks = root.findall(".//bpmn:task", namespace)
    for task in tasks:
        task_id = task.get('id')
        action_name = task.get('name')

        # Extract the performer ID
        performer_element = task.find(
            ".//bpmn:resourceRole/bpmn:resourceRef", namespace)
        if performer_element is not None:
            performer_id = performer_element.text

            # Find the participant name by performer ID
            participant = root.find(
                f".//bpmn:resource[@id='{performer_id}']", namespace)
            #participant_name = participant.get(
            #    'name') if participant is not None else "Unknown"
            participant_name = participant.get('name', 'Unknown').strip().lower()


            # Extract the data input/output association
            data_input_objects = []
            data_output_objects = []

            # Check data input association
            data_input_associations = task.findall(
                ".//bpmn:dataInputAssociation", namespace)
            for data_input_association in data_input_associations:
                source_ref = data_input_association.find(
                    "bpmn:sourceRef", namespace)
                if source_ref is not None:
                    data_object_id = source_ref.text
                    data_object = root.find(
                        f".//bpmn:dataObject[@id='{data_object_id}']", namespace)
                    if data_object is not None:
                        data_input_objects.append(('dataObject', data_object.get('name')))
                    else:
                        data_store_reference = root.find(
                            f".//bpmn:dataStoreReference[@id='{data_object_id}']", namespace)
                        if data_store_reference is not None:
                            data_store_id = data_store_reference.get(
                                'dataStoreRef')
                            data_store = root.find(
                                f".//bpmn:dataStore[@id='{data_store_id}']", namespace)
                            if data_store is not None:
                                data_input_objects.append(('dataStore', data_store.get('name')))

            # Check data output association
            data_output_associations = task.findall(
                ".//bpmn:dataOutputAssociation", namespace)
            for data_output_association in data_output_associations:
                target_ref = data_output_association.find(
                    "bpmn:targetRef", namespace)
                if target_ref is not None:
                    data_object_id = target_ref.text
                    data_object = root.find(
                        f".//bpmn:dataObject[@id='{data_object_id}']", namespace)
                    if data_object is not None:
                        data_output_objects.append(('dataObject', data_object.get('name')))
                    else:
                        data_store_reference = root.find(
                            f".//bpmn:dataStoreReference[@id='{data_object_id}']", namespace)
                        if data_store_reference is not None:
                            data_store_id = data_store_reference.get(
                                'dataStoreRef')
                            data_store = root.find(
                                f".//bpmn:dataStore[@id='{data_store_id}']", namespace)
                            if data_store is not None:
                                data_output_objects.append(('dataStore', data_store.get('name')))

            activities_info.append(
                (participant_name, action_name, data_input_objects, data_output_objects))

    return activities_info


def find_similar_requirements(requirements, threshold=0.87):
    similar_pairs = []
    nlp_docs = [(req['id'], req, nlp(req['action_name'])) for req in requirements]

    # Organizar requisitos por verb, participant e data_name
    grouped = {}
    for req_id, req, doc in nlp_docs:
        key = (req['verb'], req['participant'], req['data_name'])
        grouped.setdefault(key, []).append((req_id, req, doc))

    # Comparar só dentro do grupo
    for key, group in grouped.items():
        for i in range(len(group)):
            id1, req1, doc1 = group[i]
            for j in range(i + 1, len(group)):
                id2, req2, doc2 = group[j]
                similarity = doc1.similarity(doc2)
                if similarity >= threshold:
                    similar_pairs.append((id1, id2, similarity))

    return similar_pairs

def process_multiple_bpmn_files(file_paths, output_folder):
    try:
        all_requirements = []
        seen_requirements = set()
        requirement_idx = 1

        for file_path in file_paths:
            activities_info = extract_all_activities_info(file_path)
            model_name = os.path.splitext(os.path.basename(file_path))[0]

            for info in activities_info:
                participant_name, action_name, data_input_objects, data_output_objects = info

                for data_type, data_name in data_input_objects:
                    if data_type == 'dataStore':
                        verb = 'read'
                        requirement = f"[{model_name}] As a {participant_name}, the system shall allow me to read {data_name} in order to {action_name}."
                    else:
                        verb = 'collect'
                        requirement = f"[{model_name}] As a {participant_name}, the system shall allow me to collect {data_name} in order to {action_name}."

                    all_requirements.append({
                        'id': f"R{requirement_idx}",
                        'text': requirement.strip(),
                        'verb': verb,
                        'participant': participant_name,
                        'data_name': data_name,
                        'action_name': action_name
                    })
                    requirement_idx += 1

                for data_type, data_name in data_output_objects:
                    if data_type == 'dataStore':
                        verb = 'write'
                        requirement = f"[{model_name}] As a {participant_name}, the system shall allow me to write {data_name} in order to {action_name}."
                    else:
                        verb = 'send'
                        requirement = f"[{model_name}] As a {participant_name}, the system shall allow me to send {data_name} in order to {action_name}."

                    all_requirements.append({
                        'id': f"R{requirement_idx}",
                        'text': requirement.strip(),
                        'verb': verb,
                        'participant': participant_name,
                        'data_name': data_name,
                        'action_name': action_name
                    })
                    requirement_idx += 1

        # Criar DataFrame com todos os requisitos (inclui duplicados)
        df_all = pd.DataFrame(all_requirements)
        df_all = df_all.rename(columns={'id': 'Requirement Number', 'text': 'Requirement Description'})
        df_all = df_all[['Requirement Number', 'Requirement Description']]

        # Detectar duplicados pela similaridade
        duplicates = find_similar_requirements(all_requirements)

        # Construir um set com todos os IDs duplicados (segunda parte dos pares)
        duplicate_ids = set()
        for id1, id2, _ in duplicates:
            duplicate_ids.add(id2)  # opcionalmente id1 também, dependendo do critério

        # Agora, manter apenas os requisitos cujo ID não está nos duplicados
        unique_requirements = []
        for req in all_requirements:
            if req['id'] not in duplicate_ids:
                unique_requirements.append((req['id'], req['text']))

        df_unique = pd.DataFrame(unique_requirements, columns=['Requirement Number', 'Requirement Description'])

        # Criar DataFrame dos duplicados encontrados
        df_duplicates = pd.DataFrame(duplicates, columns=["Requirement 1", "Requirement 2", "Similarity"])

        timestamp = pd.Timestamp.now().strftime('%Y%m%d_%H%M')

        if len(file_paths) == 1:
            model_name = os.path.splitext(os.path.basename(file_paths[0]))[0]
            base_filename = f"requirements_{model_name}_{timestamp}"
        else:
            base_filename = f"requirements_multiple_models_{timestamp}"

        # Salvar os 3 ficheiros Excel
        excel_all = os.path.join(output_folder, base_filename + "_all.xlsx")
        excel_unique = os.path.join(output_folder, base_filename + "_unique.xlsx")
        excel_duplicates = os.path.join(output_folder, base_filename + "_duplicates.xlsx")

        df_all.to_excel(excel_all, index=False)
        df_unique.to_excel(excel_unique, index=False)
        df_duplicates.to_excel(excel_duplicates, index=False)

        print(f"[LOG] Excel gerado: {excel_all}")
        print(f"[LOG] Excel gerado: {excel_unique}")
        print(f"[LOG] Excel gerado: {excel_duplicates}")

        # Ajustar formatação para os ficheiros com pandas excel writer e openpyxl
        for path in [excel_all, excel_unique]:
            wb = load_workbook(path)
            ws = wb.active
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                ws.column_dimensions[column_letter].width = max_length + 2
            bold_font = Font(bold=True)
            for cell in ws['A']:
                cell.font = bold_font
            wb.save(path)

        return [excel_all, excel_unique, excel_duplicates]

    except Exception as e:
        print(f"Error processing BPMN files: {e}")
        return None