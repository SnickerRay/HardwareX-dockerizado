
document.addEventListener('DOMContentLoaded', function () {
    console.log('admin.js cargado');

    // Actualizar equipo
    const selectorEquipo = document.getElementById('equipo_actualizar');
    const inputCodigo = document.getElementById('actualizar_codigo');
    const inputTipo = document.getElementById('actualizar_tipo');
    const inputFecha = document.getElementById('actualizar_fecha');
    const inputUbicacion = document.getElementById('actualizar_ubicacion');
    const inputEstado = document.getElementById('actualizar_estado');

    if (selectorEquipo) {
        selectorEquipo.addEventListener('change', function () {
            const opcion = this.selectedOptions[0];

            if (!this.value || !opcion) {
                inputCodigo.value = '';
                inputTipo.value = '';
                inputFecha.value = '';
                inputUbicacion.value = '';
                inputEstado.value = 'operativo';
                return;
            }

            const datos = opcion.dataset;

            inputCodigo.value = datos.codigo || '';
            inputTipo.value = datos.tipo || '';
            inputFecha.value = datos.fecha || '';
            inputUbicacion.value = datos.ubicacion || '';
            inputEstado.value = datos.estado || 'operativo';

            console.log('Equipo seleccionado:', this.value);
            console.log('Estado cargado:', inputEstado.value);
        });
    }

    const modalActualizar = document.getElementById('modalActualizarEquipo');

    if (modalActualizar) {
        modalActualizar.addEventListener('hidden.bs.modal', function () {
            if (selectorEquipo) selectorEquipo.value = '';
            if (inputCodigo) inputCodigo.value = '';
            if (inputTipo) inputTipo.value = '';
            if (inputFecha) inputFecha.value = '';
            if (inputUbicacion) inputUbicacion.value = '';
            if (inputEstado) inputEstado.value = 'operativo';
        });
    }

    // Agregar equipo
    const modalAgregar = document.getElementById('modalAgregarEquipo');

    if (modalAgregar) {
        modalAgregar.addEventListener('hidden.bs.modal', function () {
            const formulario = modalAgregar.querySelector('form');
            if (formulario) formulario.reset();
        });
    }

    // Dar de baja
    const selectorEliminar = document.getElementById('equipo_eliminar');
    const infoEliminar = document.getElementById('info-equipo-eliminar');

    if (selectorEliminar) {
        selectorEliminar.addEventListener('change', function () {
            if (infoEliminar) {
                infoEliminar.classList.toggle('d-none', !this.value);
            }

            console.log('Equipo seleccionado para baja:', this.value);
        });
    }

    const modalEliminar = document.getElementById('modalEliminarEquipo');

    if (modalEliminar) {
        modalEliminar.addEventListener('hidden.bs.modal', function () {
            if (selectorEliminar) selectorEliminar.value = '';
            if (infoEliminar) infoEliminar.classList.add('d-none');
        });
    }

    // Diagnóstico de formularios
    document.querySelectorAll('form[action*="gestionar"]').forEach(function (formulario) {
        formulario.addEventListener('submit', function () {
            console.log(
                'Enviando formulario:',
                Object.fromEntries(new FormData(formulario).entries())
            );
        });
    });
});
