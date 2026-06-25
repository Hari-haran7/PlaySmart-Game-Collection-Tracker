document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltips = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltips.map(function(tooltip) {
        return new bootstrap.Tooltip(tooltip);
    });

    // Collection management via AJAX
    setupCollectionButtons();
    setupGameStatusToggles();
    setupSearchForm();
});

// Setup collection management buttons
function setupCollectionButtons() {
    // Add to collection buttons
    document.querySelectorAll('.add-to-collection').forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            const gameId = this.getAttribute('data-game-id');
            const url = `/add_to_collection/${gameId}`;
            
            // Show loading state
            this.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Adding...';
            this.disabled = true;
            
            fetch(url, {
                method: 'POST',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    // Change button to "In Collection"
                    this.innerHTML = '<i class="fas fa-check"></i> In Collection';
                    this.classList.remove('btn-primary');
                    this.classList.add('btn-success');
                    this.disabled = true;
                    
                    // Show toast notification
                    showToast('Game added to your collection!', 'success');
                }
            })
            .catch(error => {
                console.error('Error:', error);
                this.innerHTML = '<i class="fas fa-plus"></i> Add to Collection';
                this.disabled = false;
                showToast('Failed to add game. Please try again.', 'danger');
            });
        });
    });

    // Remove from collection buttons
    document.querySelectorAll('.remove-from-collection').forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            
            if (!confirm('Are you sure you want to remove this game from your collection?')) {
                return;
            }
            
            const gameId = this.getAttribute('data-game-id');
            const url = `/remove_from_collection/${gameId}`;
            const gameCard = this.closest('.game-card') || this.closest('tr');
            
            // Show loading state
            this.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>';
            this.disabled = true;
            
            fetch(url, {
                method: 'POST',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    // Remove the game card/row with animation
                    gameCard.style.opacity = '0';
                    setTimeout(() => {
                        gameCard.remove();
                    }, 500);
                    
                    // Show toast notification
                    showToast('Game removed from your collection.', 'info');
                }
            })
            .catch(error => {
                console.error('Error:', error);
                this.innerHTML = '<i class="fas fa-trash-alt"></i>';
                this.disabled = false;
                showToast('Failed to remove game. Please try again.', 'danger');
            });
        });
    });
}

// Setup game status toggles (played/completed)
function setupGameStatusToggles() {
    // Played status toggle
    document.querySelectorAll('.toggle-played').forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            updateGameStatus(this);
        });
    });

    // Completed status toggle
    document.querySelectorAll('.toggle-completed').forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            updateGameStatus(this);
        });
    });

    // Game notes
    document.querySelectorAll('.save-notes').forEach(button => {
        button.addEventListener('click', function() {
            const gameId = this.getAttribute('data-game-id');
            const notesArea = document.querySelector(`#notes-${gameId}`);
            
            if (notesArea) {
                updateGameStatus(this, notesArea.value);
            }
        });
    });
}

// Update game status via AJAX
function updateGameStatus(element, notes = null) {
    const gameId = element.getAttribute('data-game-id');
    const url = `/update_game_status/${gameId}`;
    const statusType = element.getAttribute('data-status-type');
    const originalText = element.innerHTML;
    
    // Create form data
    const formData = new FormData();
    
    if (statusType === 'played') {
        formData.append('played', element.checked ? 'true' : 'false');
    } else if (statusType === 'completed') {
        formData.append('completed', element.checked ? 'true' : 'false');
    } else if (notes !== null) {
        formData.append('notes', notes);
        // Show loading state for button
        element.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>';
        element.disabled = true;
    }
    
    fetch(url, {
        method: 'POST',
        body: formData,
        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            if (notes !== null) {
                // Reset button state
                element.innerHTML = originalText;
                element.disabled = false;
                showToast('Notes saved successfully!', 'success');
            }
        }
    })
    .catch(error => {
        console.error('Error:', error);
        if (notes !== null) {
            element.innerHTML = originalText;
            element.disabled = false;
        }
        showToast('Failed to update game status. Please try again.', 'danger');
    });
}

// Setup search form
function setupSearchForm() {
    const searchForm = document.getElementById('search-form');
    if (searchForm) {
        const searchResults = document.getElementById('search-results');
        const searchSpinner = document.getElementById('search-spinner');
        
        searchForm.addEventListener('submit', function(e) {
            if (searchSpinner) {
                searchSpinner.classList.remove('d-none');
            }
        });
    }
}

// Display toast notification
function showToast(message, type = 'info') {
    // Create toast container if it doesn't exist
    let toastContainer = document.querySelector('.toast-container');
    if (!toastContainer) {
        toastContainer = document.createElement('div');
        toastContainer.className = 'toast-container position-fixed bottom-0 end-0 p-3';
        document.body.appendChild(toastContainer);
    }
    
    // Create toast element
    const toastId = 'toast-' + Date.now();
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type} border-0`;
    toast.id = toastId;
    toast.setAttribute('role', 'alert');
    toast.setAttribute('aria-live', 'assertive');
    toast.setAttribute('aria-atomic', 'true');
    
    // Toast content
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
        </div>
    `;
    
    // Add toast to container
    toastContainer.appendChild(toast);
    
    // Initialize and show toast
    const toastInstance = new bootstrap.Toast(toast);
    toastInstance.show();
    
    // Remove toast after it's hidden
    toast.addEventListener('hidden.bs.toast', function() {
        toast.remove();
    });
}
