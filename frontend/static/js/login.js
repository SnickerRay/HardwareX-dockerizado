const registerButton = document.getElementById("register");
const loginButton = document.getElementById("login");
const container = document.getElementById("container");
const loginPassword = document.getElementById("login-password");
const showPassword = document.getElementById("show-password");

const registerForm = document.getElementById("registerForm");
const loginContainer = document.querySelector(".login-container");
const registerContainer = document.querySelector(".register-container");
const overlayRight = document.querySelector(".overlay-right");
const overlayLeft = document.querySelector(".overlay-left");

// =========================================
// CAMBIO ENTRE INICIO DE SESIÓN Y REGISTRO
// =========================================

const setRegistrationActive = (active) => {
    if (!container) return;

    container.classList.toggle("right-panel-active", active);

    if (loginContainer) loginContainer.inert = active;
    if (registerContainer) registerContainer.inert = !active;
    if (overlayRight) overlayRight.inert = active;

    if (overlayLeft) {
        overlayLeft.inert = !active;
        overlayLeft.setAttribute("aria-hidden", String(!active));
    }

    if (overlayRight) {
        overlayRight.setAttribute("aria-hidden", String(active));
    }
};

if (registerButton && container) {
    registerButton.addEventListener("click", () => {
        setRegistrationActive(true);
    });
}

if (loginButton && container) {
    loginButton.addEventListener("click", () => {
        setRegistrationActive(false);
    });
}

// =========================================
// MOSTRAR / OCULTAR CONTRASEÑA DEL LOGIN
// =========================================

if (showPassword && loginPassword) {
    showPassword.addEventListener("change", () => {
        loginPassword.type = showPassword.checked ? "text" : "password";
    });
}

// =========================================
// ASISTENTE DE REGISTRO
// =========================================

if (registerForm) {
    const steps = Array.from(
        registerForm.querySelectorAll(".wizard-step")
    );

    const progressSteps = Array.from(
        registerForm.querySelectorAll(".wizard-progress-step")
    );

    const backButton = document.getElementById("wizardBack");
    const nextButton = document.getElementById("wizardNext");
    const submitButton = document.getElementById("wizardSubmit");

    let currentStep = 0;

    // Actualizar indicadores visuales de los campos.
    const fields = registerForm.querySelectorAll(
        ".validated-input input"
    );

    fields.forEach((field) => {
        const updateValidity = () => {
            const wrapper = field.closest(".validated-input");

            if (!wrapper) return;

            wrapper.classList.toggle(
                "is-valid",
                field.value.length > 0 && field.validity.valid
            );

            wrapper.classList.toggle(
                "is-invalid",
                field.value.length > 0 && !field.validity.valid
            );
        };

        field.addEventListener("input", updateValidity);
        field.addEventListener("change", updateValidity);

        updateValidity();
    });

    // Mostrar un paso específico.
    const showStep = (stepIndex) => {
        currentStep = stepIndex;

        steps.forEach((step, index) => {
            const isActive = index === stepIndex;

            step.hidden = !isActive;
            step.classList.toggle("is-active", isActive);
            step.setAttribute("aria-hidden", String(!isActive));
            step.inert = !isActive;
        });

        progressSteps.forEach((progress, index) => {
            progress.classList.toggle(
                "is-active",
                index === stepIndex
            );

            progress.classList.toggle(
                "is-complete",
                index < stepIndex
            );
        });

        backButton.hidden = stepIndex === 0;
        nextButton.hidden = stepIndex === steps.length - 1;
        submitButton.hidden = stepIndex !== steps.length - 1;
    };

    // Validar únicamente los campos del paso actual.
    const validateCurrentStep = () => {
        const currentFields = steps[currentStep].querySelectorAll(
            "input, select, textarea"
        );

        for (const field of currentFields) {
            if (!field.checkValidity()) {
                field.reportValidity();
                field.focus();
                return false;
            }
        }

        return true;
    };

    // Continuar al siguiente paso.
    nextButton.addEventListener("click", () => {
        if (!validateCurrentStep()) return;

        if (currentStep < steps.length - 1) {
            showStep(currentStep + 1);
        }
    });

    // Regresar al paso anterior.
    backButton.addEventListener("click", () => {
        if (currentStep > 0) {
            showStep(currentStep - 1);
        }
    });

    // Comprobar todos los pasos antes de enviar a Django.
    registerForm.addEventListener("submit", (event) => {
        for (let index = 0; index < steps.length; index++) {
            const stepFields = steps[index].querySelectorAll(
                "input, select, textarea"
            );

            for (const field of stepFields) {
                if (!field.checkValidity()) {
                    event.preventDefault();

                    showStep(index);

                    requestAnimationFrame(() => {
                        field.reportValidity();
                        field.focus();
                    });

                    return;
                }
            }
        }

        // Si todo está válido, el formulario se envía normalmente.
    });

    // Inicializar el asistente.
    showStep(0);

    // Si Django devuelve un error, mantener visible el registro.
    if (
        registerForm.querySelector(".error-message") &&
        container
    ) {
        setRegistrationActive(true);
    }
}