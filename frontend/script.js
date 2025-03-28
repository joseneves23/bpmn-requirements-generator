document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const fileNameDisplay = document.getElementById('fileName');
    const uploadBtn = document.getElementById('uploadBtn');
    
    // Function to generate a filename with timestamp
    function generateFileName(isSingleFile = false) {
    const now = new Date();
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const day = String(now.getDate()).padStart(2, '0');
    const hours = String(now.getHours()).padStart(2, '0');
    const minutes = String(now.getMinutes()).padStart(2, '0');

    // Corrigir para usar fileInput.files
    if (isSingleFile && fileInput.files.length === 1) {
        const baseName = fileInput.files[0].name.replace(/\.[^/.]+$/, '');
        return `requirements_${baseName}_${year}${month}${day}_${hours}${minutes}.xlsx`;
    }

    return `requirements_multiple_models_${year}${month}${day}_${hours}${minutes}.xlsx`;
}

    // Função para abrir seletor de arquivo quando clicar na zona
    dropZone.addEventListener('click', (e) => {
        if (e.target === dropZone) {
            fileInput.click();
        }
    });

    // Prevent default drag behaviors
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
        document.body.addEventListener(eventName, preventDefaults, false);
    });

    // Highlight drop zone when item is dragged over it
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, highlight, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, unhighlight, false);
    });

    // Handle dropped files
    dropZone.addEventListener('drop', handleDrop, false);

    // Handle file input selection
    fileInput.addEventListener('change', handleFiles, false);

    // Upload button click
    uploadBtn.addEventListener('click', uploadFiles);

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    function highlight() {
        dropZone.classList.add('dragover');
    }

    function unhighlight() {
        dropZone.classList.remove('dragover');
    }

    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        handleFiles({ target: { files: files } });
    }

    function handleFiles(event) {
        const files = event.target.files;
        
        if (files.length > 0) {
            // Verificar se todos os arquivos são .bpmn
            const allBpmnFiles = Array.from(files).every(file => file.name.endsWith('.bpmn'));
            
            if (allBpmnFiles) {
                // Adiciona detalhes dos arquivos
                const fileNames = Array.from(files).map(file => file.name).join(', ');
                const totalSize = Array.from(files).reduce((acc, file) => acc + file.size, 0);
                
                fileNameDisplay.textContent = `${files.length} BPMN files (${(totalSize / 1024).toFixed(2)} KB)`;
                fileNameDisplay.classList.add('file-selected');
                uploadBtn.style.display = 'inline-block';
                
                // Crucial change: Set the files in the file input
                fileInput.files = files;
            } else {
                fileNameDisplay.textContent = 'Please select only .bpmn files';
                fileNameDisplay.classList.remove('file-selected');
                uploadBtn.style.display = 'none';
            }
        }
    }

    function uploadFiles() {
        const files = fileInput.files;
        
        if (!files || files.length === 0) {
            alert('Please select files to upload');
            return;
        }

        const formData = new FormData();
        
        // Append multiple files
        for (let i = 0; i < files.length; i++) {
            formData.append('files', files[i]);
        }

        fetch('http://localhost:5000/upload', {
            method: 'POST',
            body: formData
        })
        .then(response => {
            if (!response.ok) {
                throw new Error('Upload failed');
            }
            return response.blob();
        })
        .then(blob => {
            // Create a link element and trigger download
            const downloadLink = document.createElement('a');
            const suggestedFileName = generateFileName(files.length === 1);
            downloadLink.href = window.URL.createObjectURL(blob);
            downloadLink.download = suggestedFileName;
            document.body.appendChild(downloadLink);
            downloadLink.click();
            document.body.removeChild(downloadLink);

            // Reset display
            fileNameDisplay.textContent = '';
            uploadBtn.style.display = 'none';
            fileInput.value = ''; // Clear the file input
        })
        .catch(error => {
            console.error('Error:', error);
            alert('Upload failed: ' + error.message);
        });
    }

    // Attach uploadFiles function to window for onclick
    window.uploadFiles = uploadFiles;
});