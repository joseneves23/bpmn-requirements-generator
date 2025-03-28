import xml.etree.ElementTree as ET
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font
import os

def extract_all_activities_info(file_path):
    # Esta função permanece a mesma do código anterior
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
            participant_name = participant.get(
                'name') if participant is not None else "Unknown"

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

def process_multiple_bpmn_files(file_paths, output_folder):
    try:
        all_requirements = []
        seen_requirements = set()
        requirement_idx = 1

        for file_path in file_paths:
            activities_info = extract_all_activities_info(file_path)
            
            # Nome do modelo
            model_name = os.path.splitext(os.path.basename(file_path))[0]
            
            for info in activities_info:
                participant_name, action_name, data_input_objects, data_output_objects = info
                        
                # Processar objetos de entrada
                for data_type, data_name in data_input_objects:
                    if data_type == 'dataStore':
                        requirement = f"[{model_name}] As a {participant_name}, the system shall allow me to read {data_name} in order to {action_name}."
                    else:
                        requirement = f"[{model_name}] As a {participant_name}, the system shall allow me to collect {data_name} in order to {action_name}."
                    
                    if requirement not in seen_requirements:
                        all_requirements.append((f"R{requirement_idx}", requirement.strip()))
                        seen_requirements.add(requirement)
                        requirement_idx += 1
                
                # Processar objetos de saída
                for data_type, data_name in data_output_objects:
                    if data_type == 'dataStore':
                        requirement = f"[{model_name}] As a {participant_name}, the system shall allow me to write {data_name} in order to {action_name}."
                    else:
                        requirement = f"[{model_name}] As a {participant_name}, the system shall allow me to send {data_name} in order to {action_name}."
                    
                    if requirement not in seen_requirements:
                        all_requirements.append((f"R{requirement_idx}", requirement.strip()))
                        seen_requirements.add(requirement)
                        requirement_idx += 1

        # Criar DataFrame e salvar em Excel
        # Se for apenas um modelo, usar o nome do modelo original
        if len(file_paths) == 1:
            model_name = os.path.splitext(os.path.basename(file_paths[0]))[0]
            excel_filename = f"requirements_{model_name}_{pd.Timestamp.now().strftime('%Y%m%d_%H%M')}.xlsx"
        else:
            excel_filename = f"requirements_multiple_models_{pd.Timestamp.now().strftime('%Y%m%d_%H%M')}.xlsx"
            
        excel_path = os.path.join(output_folder, excel_filename)

        df = pd.DataFrame(all_requirements, columns=['Requirement Number', 'Requirement Description'])
        df.to_excel(excel_path, index=False)

        # Ajustar formatação do Excel
        wb = load_workbook(excel_path)
        ws = wb.active

        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            ws.column_dimensions[column_letter].width = max_length + 2

        # Formatar coluna de ID em negrito
        bold_font = Font(bold=True)
        for cell in ws['A']:
            cell.font = bold_font

        wb.save(excel_path)
        return excel_path

    except Exception as e:
        print(f"Error processing BPMN files: {e}")
        return None