document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const fileInfo = document.getElementById('fileInfo');
    const fileDetails = document.getElementById('fileDetails');
    const uploadBtn = document.getElementById('uploadBtn');
    const errorMessage = document.getElementById('errorMessage');
    const errorText = document.getElementById('errorText');
    const loadingSpinner = document.getElementById('loadingSpinner');
    const buttonText = document.getElementById('buttonText');

    // Event listeners
    dropZone.addEventListener('click', (e) => {
        if (e.target === dropZone || e.target.closest('.drop-zone-content')) {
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

    function showError(message) {
        errorText.textContent = message;
        errorMessage.classList.add('show');
        setTimeout(() => {
            errorMessage.classList.remove('show');
        }, 5000);
    }

    function handleFiles(event) {
        const files = event.target.files;
        
        // Hide previous error
        errorMessage.classList.remove('show');

        if (files.length > 0) {
            // Verify all files are .bpmn
            const allBpmnFiles = Array.from(files).every(file => 
                file.name.toLowerCase().endsWith('.bpmn')
            );

            if (allBpmnFiles) {
                const totalSize = Array.from(files).reduce((acc, file) => acc + file.size, 0);
                const sizeInKB = (totalSize / 1024).toFixed(2);
                
                let fileText;
                if (files.length === 1) {
                    fileText = `${files[0].name} (${sizeInKB} KB)`;
                } else {
                    fileText = `${files.length} BPMN files selected (${sizeInKB} KB total)`;
                }
                
                fileDetails.textContent = fileText;
                fileInfo.classList.add('show');
                uploadBtn.classList.add('show');

                // Update file input
                try {
                    fileInput.files = files;
                } catch (e) {
                    // Fallback for browsers that don't allow setting files
                    console.warn('Cannot set files on input:', e);
                }
            } else {
                showError('Please select only .bpmn files');
                resetUI();
            }
        } else {
            resetUI();
        }
    }

    function resetUI() {
        fileInfo.classList.remove('show');
        uploadBtn.classList.remove('show');
        fileInput.value = '';
    }

    function setLoading(loading) {
        if (loading) {
            loadingSpinner.style.display = 'inline-block';
            buttonText.textContent = 'Processing...';
            uploadBtn.disabled = true;
        } else {
            loadingSpinner.style.display = 'none';
            buttonText.textContent = 'Process Files';
            uploadBtn.disabled = false;
        }
    }

    function uploadFiles() {
        const files = fileInput.files;

        if (!files || files.length === 0) {
            showError('Please select files to upload');
            return;
        }

        setLoading(true);
        const formData = new FormData();

        for (let i = 0; i < files.length; i++) {
            formData.append('files', files[i]);
        }

        fetch('http://localhost:5000/upload', {
            method: 'POST',
            body: formData
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`Upload failed: ${response.status} ${response.statusText}`);
            }
            
            // Get filename from Content-Disposition header
            const disposition = response.headers.get('Content-Disposition');
            let filename = 'requirements_bundle.zip';

            if (disposition && disposition.indexOf('attachment') !== -1) {
                const filenameRegex = /filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/;
                const matches = filenameRegex.exec(disposition);
                if (matches != null && matches[1]) {
                    filename = matches[1].replace(/['"]/g, '');
                }
            }

            return response.blob().then(blob => ({ blob, filename }));
        })
        .then(({ blob, filename }) => {
            // Create download link
            const downloadLink = document.createElement('a');
            downloadLink.href = window.URL.createObjectURL(blob);
            downloadLink.download = filename;
            document.body.appendChild(downloadLink);
            downloadLink.click();
            document.body.removeChild(downloadLink);

            // Reset UI
            resetUI();
            
            // Show success feedback
            buttonText.textContent = 'Download Complete!';
            setTimeout(() => {
                buttonText.textContent = 'Process Files';
            }, 3000);
        })
        .catch(error => {
            console.error('Error:', error);
            showError(error.message || 'Upload failed. Please try again.');
        })
        .finally(() => {
            setLoading(false);
        });
    }
});