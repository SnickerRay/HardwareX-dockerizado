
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


    // ==========================================
    // GESTIÓN DEL INVENTARIO DE PIEZAS
    // ==========================================

    const modalAgregarPieza = document.getElementById('modalAgregarPieza');
    const modalActualizarPieza = document.getElementById('modalActualizarPieza');
    const botonAgregarPieza = document.getElementById('abrirModalAgregarPieza');

    // Abrir modal de registro
    if (botonAgregarPieza && modalAgregarPieza) {
        botonAgregarPieza.addEventListener('click', function () {
            modalAgregarPieza.classList.remove('hidden');
        });
    }

    // Abrir modal de actualización y cargar datos
    document.querySelectorAll('.btn-editar-pieza').forEach(function (boton) {
        boton.addEventListener('click', function () {
            if (!modalActualizarPieza) return;

            document.getElementById('actualizar_id_pieza').value =
                this.dataset.id || '';

            document.getElementById('actualizar_modelo').value =
                this.dataset.modelo || '';

            document.getElementById('actualizar_serie').value =
                this.dataset.serie || '';

            document.getElementById('actualizar_estado').value =
                this.dataset.estado || 'stock';

            modalActualizarPieza.classList.remove('hidden');
        });
    });

    // Cerrar modales mediante botones
    document.querySelectorAll('[data-cerrar-modal]').forEach(function (boton) {
        boton.addEventListener('click', function () {
            const modal = document.getElementById(this.dataset.cerrarModal);

            if (modal) {
                modal.classList.add('hidden');
            }
        });
    });

    // Cerrar al hacer clic fuera del formulario
    document.querySelectorAll('#modalAgregarPieza, #modalActualizarPieza')
        .forEach(function (modal) {
            modal.addEventListener('click', function (evento) {
                if (evento.target === modal) {
                    modal.classList.add('hidden');
                }
            });
        });

    // Confirmar baja lógica
    document.querySelectorAll('.form-baja-pieza').forEach(function (formulario) {
        formulario.addEventListener('submit', function (evento) {
            const confirmar = window.confirm(
                '¿Estás seguro de dar de baja esta pieza? ' +
                'Se conservará su registro y se guardará el movimiento en el historial.'
            );

            if (!confirmar) {
                evento.preventDefault();
            }
        });
    });

});
