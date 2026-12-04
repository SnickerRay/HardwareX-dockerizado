
document.addEventListener('DOMContentLoaded', () => {

    // ==========================================
    // ELEMENTOS DEL PERFIL
    // ==========================================

    const nameInput = document.getElementById('nombre_usuario');
    const headerName = document.getElementById('header-name');

    const wizardButtons = document.querySelectorAll('.wizard-btn');
    const stepPanels = document.querySelectorAll('.step-panel');
    const formActions = document.querySelector('.form-actions');

    const profileForm = document.getElementById('profile-form');


    // ==========================================
    // ACTUALIZAR NOMBRE DE USUARIO
    // ==========================================

    if (nameInput && headerName) {

        nameInput.addEventListener('input', () => {
            headerName.textContent = nameInput.value || 'Usuario';
        });

    }


    // ==========================================
    // NAVEGACIÓN ENTRE SECCIONES
    // ==========================================

    wizardButtons.forEach(button => {

        button.addEventListener('click', () => {

            const target = button.dataset.target;

            wizardButtons.forEach(btn => {
                btn.classList.toggle('active', btn === button);
            });

            stepPanels.forEach(panel => {
                panel.classList.toggle(
                    'active',
                    panel.dataset.step === target
                );
            });

            if (formActions) {
                formActions.style.display =
                    target === '1' ? 'flex' : 'none';
            }

        });

    });


    // ==========================================
    // VALIDACIÓN BÁSICA DEL FORMULARIO
    // ==========================================

    if (profileForm) {

        profileForm.addEventListener('submit', () => {

            const saveButton = document.getElementById('save-button');

            if (saveButton) {
                saveButton.disabled = true;
                saveButton.textContent = 'Guardando...';
            }

        });

    }

});
