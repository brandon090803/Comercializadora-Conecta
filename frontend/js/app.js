
// Dirección del servidor local de la sucursal
const API_URL = "http://127.0.0.1:8001";

// Consultar productos registrados
async function consultarProductos() {

    const tabla = document.getElementById("lista-productos");

    try {

        const respuesta = await fetch(`${API_URL}/productos/`);

        if (!respuesta.ok) {
            throw new Error("No fue posible consultar los productos");
        }

        const productos = await respuesta.json();

// Limpiar contenido anterior
        tabla.innerHTML = "";

// Recorrer los productos recibidos
        productos.forEach(producto => {

            const fila = document.createElement("tr");

            const datos = [
                producto.sku,
                producto.nombre,
                producto.descripcion || "Sin descripción",
                new Intl.NumberFormat("es-CO", {
                    style: "currency",
                    currency: "COP",
                    maximumFractionDigits: 0
                }).format(producto.precio),
                producto.activo ? "Activo" : "Inactivo"
            ];

            datos.forEach(dato => {
                const celda = document.createElement("td");
                celda.textContent = dato;
                fila.appendChild(celda);
            });

            tabla.appendChild(fila);

        });

        console.log("Productos cargados correctamente:", productos);

    } catch (error) {

        console.error("Error consultando productos:", error);

        tabla.innerHTML = `
            <tr>
                <td colspan="5">
                    No fue posible cargar los productos.
                </td>
            </tr>
        `;
    }
}


// Navegación al módulo de productos
document.getElementById("link-productos").addEventListener("click", function(event) {

    event.preventDefault();

// Ocultar el panel principal
    document.querySelector("main > .encabezado").hidden = true;
    document.querySelector("main > .indicadores").hidden = true;
    document.querySelector("main > .actividad").hidden = true;
    document.getElementById("vista-inventarios").hidden = true;
    document.getElementById("vista-reportes").hidden = true;

// Mostrar productos
    document.getElementById("vista-productos").hidden = false;

// Actualizar menú activo
    document.querySelectorAll(".sidebar nav a").forEach(enlace => {
        enlace.classList.remove("activo");
    });

    this.classList.add("activo");
    actualizarDashboard();

// Consultar productos
    consultarProductos();

});



// Consultar inventario de la sucursal
async function consultarInventarios() {

    const tabla = document.getElementById("lista-inventarios");

    try {

// Consultar inventarios y productos
        const [respuestaInventarios, respuestaProductos] = await Promise.all([
            fetch(`${API_URL}/inventarios/`),
            fetch(`${API_URL}/productos/`)
        ]);

        if (!respuestaInventarios.ok || !respuestaProductos.ok) {
            throw new Error("No fue posible consultar la información");
        }

        const inventarios = await respuestaInventarios.json();
        const productos = await respuestaProductos.json();

// Limpiar tabla
        tabla.innerHTML = "";

// Relacionar inventarios con productos
        inventarios.forEach(inventario => {

            const producto = productos.find(
                p => p.id === inventario.producto_id
            );

            const sku = producto ? producto.sku : "Sin SKU";

            let estado = "";

            if (inventario.cantidad === 0) {
                estado = "Agotado";
            } else if (inventario.cantidad <= 5) {
                estado = "Stock bajo";
            } else {
                estado = "Disponible";
            }

            const fila = document.createElement("tr");

            const datos = [
                sku,
                inventario.producto,
                inventario.cantidad,
                estado
            ];

            datos.forEach(dato => {

                const celda = document.createElement("td");
                celda.textContent = dato;
                fila.appendChild(celda);

            });

            tabla.appendChild(fila);

        });

        console.log("Inventarios cargados correctamente:", inventarios);

    } catch (error) {

        console.error("Error consultando inventarios:", error);

        tabla.innerHTML = `
            <tr>
                <td colspan="4">No fue posible cargar el inventario.</td>
            </tr>
        `;
    }
}


// Navegación al módulo de inventarios
document.getElementById("link-inventarios").addEventListener("click", function(event) {

    event.preventDefault();

// Ocultar las demás secciones
    document.querySelector("main > .encabezado").hidden = true;
    document.querySelector("main > .indicadores").hidden = true;
    document.querySelector("main > .actividad").hidden = true;
    document.getElementById("vista-productos").hidden = true;
    document.getElementById("vista-reportes").hidden = true;

// Mostrar inventarios
    document.getElementById("vista-inventarios").hidden = false;

// Actualizar menú activo
    document.querySelectorAll(".sidebar nav a").forEach(enlace => {
        enlace.classList.remove("activo");
    });

    this.classList.add("activo");

// Consultar información
    consultarInventarios();

});




// MÓDULO DE VENTAS
// Cargar productos en el selector de ventas
async function cargarProductosVenta() {

    const selector = document.getElementById("producto-venta");

    try {

        const respuesta = await fetch(`${API_URL}/productos/`);

        if (!respuesta.ok) {
            throw new Error("No se pudieron cargar los productos");
        }

        const productos = await respuesta.json();

        selector.innerHTML = '<option value="">Seleccione un producto</option>';

        productos.forEach(producto => {

            if (producto.activo) {

                const opcion = document.createElement("option");

                opcion.value = producto.id;
                opcion.textContent = `${producto.sku} - ${producto.nombre}`;

                selector.appendChild(opcion);

            }

        });

    } catch (error) {

        console.error("Error cargando productos para ventas:", error);

        selector.innerHTML = '<option value="">Error al cargar productos</option>';

    }
}


// Registrar una nueva venta
document.getElementById("formulario-venta").addEventListener("submit", async function(event) {

    event.preventDefault();

    const productoId = Number(document.getElementById("producto-venta").value);
    const cantidad = Number(document.getElementById("cantidad-venta").value);

    const mensaje = document.getElementById("mensaje-venta");
    const boton = this.querySelector("button[type='submit']");

    if (!productoId || cantidad < 1 || !Number.isInteger(cantidad)) {

        mensaje.className = "mensaje-error";
        mensaje.textContent = "Selecciona un producto e ingresa una cantidad válida.";

        return;
    }

    boton.disabled = true;
    boton.textContent = "Registrando...";

    try {

        const respuesta = await fetch(`${API_URL}/ventas/`, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                sucursal_id: 1,
                productos: [
                    {
                        producto_id: productoId,
                        cantidad: cantidad
                    }
                ]
            })

        });

        const resultado = await respuesta.json();

        if (!respuesta.ok) {

            throw new Error(resultado.detail || "No fue posible registrar la venta");

        }

        mensaje.className = "mensaje-exito";
        mensaje.textContent = "¡Venta registrada correctamente! El inventario local ha sido actualizado.";

        // Limpiar formulario
        document.getElementById("formulario-venta").reset();

        // Actualizar ventas pendientes
        await consultarVentasPendientes();

        // Actualizar existencias del inventario
        await consultarInventarios();

        //actualizar indicador de dashboard
        await actualizarDashboard();

    } catch (error) {

        mensaje.className = "mensaje-error";
        mensaje.textContent = error.message;

    } finally {

        boton.disabled = false;
        boton.textContent = "Registrar venta";

    }

});


// Consultar ventas pendientes de sincronización
async function consultarVentasPendientes() {

    const tabla = document.getElementById("lista-ventas-pendientes");

    try {

        const respuesta = await fetch(`${API_URL}/ventas/pendientes`);

        if (!respuesta.ok) {
            throw new Error("No se pudieron consultar las ventas");
        }

        const ventas = await respuesta.json();

        tabla.innerHTML = "";

        if (ventas.length === 0) {

            tabla.innerHTML = `
                <tr>
                    <td colspan="4">No hay ventas pendientes.</td>
                </tr>
            `;

            return;
        }

        ventas.forEach(venta => {

            const fila = document.createElement("tr");

            const datos = [
                venta.id,
                venta.codigo_operacion,
                new Intl.NumberFormat("es-CO", {
                    style: "currency",
                    currency: "COP",
                    maximumFractionDigits: 0
                }).format(venta.total),
                venta.estado
            ];

            datos.forEach(dato => {

                const celda = document.createElement("td");
                celda.textContent = dato;
                fila.appendChild(celda);

            });

            tabla.appendChild(fila);

        });

    } catch (error) {

        console.error("Error consultando ventas pendientes:", error);

        tabla.innerHTML = `
            <tr>
                <td colspan="4">No fue posible consultar las ventas pendientes.</td>
            </tr>
        `;

    }
}



// CONSULTAR ENTRADAS DE MERCANCÍA PENDIENTES

async function consultarEntradasPendientes() {

    const tabla = document.getElementById(
        "lista-entradas-pendientes"
    );

    try {

        const respuesta = await fetch(
            `${API_URL}/mercancia/entradas/pendientes`
        );

        if (!respuesta.ok) {
            throw new Error("No se pudieron consultar las entradas.");
        }

        const entradas = await respuesta.json();

        tabla.innerHTML = "";

        if (entradas.length === 0) {

            tabla.innerHTML = `
                <tr>
                    <td colspan="6">
                        No hay entradas pendientes.
                    </td>
                </tr>
            `;

            return;
        }

        entradas.forEach(entrada => {

            const fila = document.createElement("tr");

            const datos = [
                entrada.entrada_id,
                entrada.codigo_operacion,
                entrada.producto,
                entrada.sku,
                entrada.cantidad,
                entrada.estado
            ];

            datos.forEach(dato => {

                const celda = document.createElement("td");

                celda.textContent = dato;

                fila.appendChild(celda);

            });

            tabla.appendChild(fila);

        });

    } catch (error) {

        console.error(
            "Error consultando entradas pendientes:",
            error
        );

        tabla.innerHTML = `
            <tr>
                <td colspan="6">
                    No fue posible consultar las entradas pendientes.
                </td>
            </tr>
        `;

    }
}


// Navegación al módulo de ventas
document.getElementById("link-ventas").addEventListener("click", function(event) {

    event.preventDefault();

// Ocultar las demás vistas
    document.querySelector("main > .encabezado").hidden = true;
    document.querySelector("main > .indicadores").hidden = true;
    document.querySelector("main > .actividad").hidden = true;
    document.getElementById("vista-productos").hidden = true;
    document.getElementById("vista-inventarios").hidden = true;
    document.getElementById("vista-reportes").hidden = true;

// Mostrar ventas
    document.getElementById("vista-ventas").hidden = false;

// Actualizar menú
    document.querySelectorAll(".sidebar nav a").forEach(enlace => {
        enlace.classList.remove("activo");
    });

    this.classList.add("activo");

    // Cargar información
    cargarProductosVenta();
    consultarVentasPendientes();

});


// NAVEGACIÓN AL MÓDULO DE MERCANCÍA

// Ocultar mercancía cuando se selecciona otro módulo
document.querySelector(".sidebar nav").addEventListener("click", function(event) {

    const enlace = event.target.closest("a");

    if (enlace && enlace.id !== "link-mercancia") {
        document.getElementById("vista-mercancia").hidden = true;
    }

});


// Mostrar módulo de mercancía
document.getElementById("link-mercancia").addEventListener("click", function(event) {

    event.preventDefault();

// Ocultar dashboard
    document.querySelector("main > .encabezado").hidden = true;
    document.querySelector("main > .indicadores").hidden = true;
    document.querySelector("main > .actividad").hidden = true;

// Ocultar los demás módulos
    document.getElementById("vista-productos").hidden = true;
    document.getElementById("vista-inventarios").hidden = true;
    document.getElementById("vista-ventas").hidden = true;
    document.getElementById("vista-sincronizacion").hidden = true;
    document.getElementById("vista-reportes").hidden = true;

// Mostrar mercancía
    document.getElementById("vista-mercancia").hidden = false;

// Actualizar menú activo
    document.querySelectorAll(".sidebar nav a").forEach(enlace => {
        enlace.classList.remove("activo");
    });

    this.classList.add("activo");

});


// NAVEGACIÓN AL INICIO

document.getElementById("link-inicio").addEventListener("click", function(event) {

    event.preventDefault();

// Ocultar todos los módulos
    document.getElementById("vista-productos").hidden = true;
    document.getElementById("vista-inventarios").hidden = true;
    document.getElementById("vista-ventas").hidden = true;
    document.getElementById("vista-sincronizacion").hidden = true;
    document.getElementById("vista-reportes").hidden = true;

// Mostrar dashboard principal
    document.querySelector("main > .encabezado").hidden = false;
    document.querySelector("main > .indicadores").hidden = false;
    document.querySelector("main > .actividad").hidden = false;

// Actualizar menú activo
    document.querySelectorAll(".sidebar nav a").forEach(enlace => {
        enlace.classList.remove("activo");
    });

    this.classList.add("activo");

});




// MÓDULO DE SINCRONIZACIÓN

let fechaUltimaSincronizacion = "--";


// DETECCIÓN DE CONEXIÓN CENTRAL Y LOCAL

let estadoAnterior = null;
let temporizadorConexion = null;

async function verificarServidorCentral() {

    const indicador = document.getElementById("indicador-conexion");
    const texto = document.getElementById("texto-conexion");

    try {

// Primero comprobamos el servidor local
        const respuestaLocal = await fetch(`${API_URL}/salud`);

        if (!respuestaLocal.ok) {
            throw new Error("Servidor local no disponible");
        }

// Después comprobamos el servidor central
        const respuestaCentral = await fetch(
            `${API_URL}/salud/central`,
            { cache: "no-store" }
        );

        if (!respuestaCentral.ok) {
            throw new Error("No fue posible verificar el servidor central");
        }

        const resultado = await respuestaCentral.json();

        clearTimeout(temporizadorConexion);

        if (resultado.estado === "conectado") {

            estadoAnterior = "central";

            indicador.className = "estado-conexion estado-central";
            texto.textContent = "Conectado al servidor central";

        } else {

            if (estadoAnterior !== "local" &&
                estadoAnterior !== "desconectado") {

                estadoAnterior = "desconectado";

                indicador.className = "estado-conexion estado-desconectado";
                texto.textContent = "Fuera de conexión central";

                temporizadorConexion = setTimeout(() => {

                    indicador.className = "estado-conexion estado-local";
                    texto.textContent = "Conectado al servidor local";

                    estadoAnterior = "local";

                }, 5000);

            } else {

                estadoAnterior = "local";

                indicador.className = "estado-conexion estado-local";
                texto.textContent = "Conectado al servidor local";

            }

        }

    } catch (error) {

        clearTimeout(temporizadorConexion);

        indicador.className = "estado-conexion estado-desconectado";
        texto.textContent = "Servidor local no disponible";

        console.error("Error verificando conexión:", error);

    }

}


// Actualizar ventas y entradas pendientes
async function actualizarTotalPendientes() {

    const indicadorVentas = document.getElementById("total-pendientes");
    const indicadorEntradas = document.getElementById("total-entradas-pendientes");

    try {

        const [respuestaVentas, respuestaEntradas] = await Promise.all([
            fetch(`${API_URL}/ventas/pendientes`),
            fetch(`${API_URL}/mercancia/entradas/pendientes`)
        ]);

        if (!respuestaVentas.ok || !respuestaEntradas.ok) {
            throw new Error("Error consultando operaciones pendientes.");
        }

        const ventas = await respuestaVentas.json();
        const entradas = await respuestaEntradas.json();

        indicadorVentas.textContent = ventas.length;
        indicadorEntradas.textContent = entradas.length;

    } catch (error) {

        console.error("Error consultando pendientes:", error);

    }
}


// Ejecutar sincronización
async function ejecutarSincronizacion() {

    const boton = document.getElementById("boton-sincronizar");
    const mensaje = document.getElementById("mensaje-sincronizacion");

    boton.disabled = true;
    boton.textContent = "Sincronizando...";

    mensaje.textContent = "";
    mensaje.className = "";

    try {

        const respuesta = await fetch(
            `${API_URL}/sincronizacion/ejecutar`,
            {
                method: "POST"
            }
        );

        const resultado = await respuesta.json();

        if (!respuesta.ok) {
            throw new Error(resultado.detail || "Error en la sincronización");
        }

        fechaUltimaSincronizacion = new Date().toLocaleTimeString("es-CO");

        document.getElementById("ultima-sincronizacion").textContent =
            fechaUltimaSincronizacion;

        mensaje.className = "mensaje-exito";

mensaje.textContent =
    `Sincronización finalizada. ` +
    `Ventas: ${resultado.ventas_sincronizadas} sincronizadas, ` +
    `${resultado.ventas_con_error} con errores. ` +
    `Entradas de mercancía: ${resultado.entradas_sincronizadas} sincronizadas, ` +
    `${resultado.entradas_con_error} con errores.`;

        await actualizarTotalPendientes();

        await consultarVentasPendientes();

        await verificarServidorCentral();

        await actualizarDashboard();

        await consultarEntradasPendientes();

    } catch (error) {

        mensaje.className = "mensaje-error";
        mensaje.textContent = error.message;

    } finally {

        boton.disabled = false;
        boton.textContent = "Sincronizar ahora";

    }

}


// Botón de sincronización
document.getElementById("boton-sincronizar").addEventListener(
    "click",
    ejecutarSincronizacion
);


// Navegación al módulo de sincronización
document.getElementById("link-sincronizacion").addEventListener("click", function(event) {

    event.preventDefault();

// Ocultar las demás vistas
    document.querySelector("main > .encabezado").hidden = true;
    document.querySelector("main > .indicadores").hidden = true;
    document.querySelector("main > .actividad").hidden = true;

    document.getElementById("vista-productos").hidden = true;
    document.getElementById("vista-inventarios").hidden = true;
    document.getElementById("vista-ventas").hidden = true;
    document.getElementById("vista-sincronizacion").hidden = true;
    document.getElementById("vista-reportes").hidden = true;

// Mostrar sincronización
    document.getElementById("vista-sincronizacion").hidden = false;

// Actualizar menú
    document.querySelectorAll(".sidebar nav a").forEach(enlace => {
        enlace.classList.remove("activo");
    });

    this.classList.add("activo");

// Consultar información
    verificarServidorCentral();
    actualizarTotalPendientes();
    consultarEntradasPendientes();

});



// ACTUALIZAR DASHBOARD GERENCIAL

async function actualizarDashboard() {

    try {

        const respuesta = await fetch(`${API_URL}/dashboard/resumen`);

        if (!respuesta.ok) {
            throw new Error("No se pudo consultar el dashboard");
        }

        const datos = await respuesta.json();

// Productos registrados
        document.getElementById("total-productos").textContent =
            datos.productos;

// Unidades disponibles
        document.getElementById("total-inventario").textContent =
            datos.unidades_disponibles;

// Ventas pendientes
        document.getElementById("total-ventas-pendientes").textContent =
            datos.ventas_pendientes;

// Total de ventas
        const totalVentas = document.getElementById("total-ventas");

        if (totalVentas) {
            totalVentas.textContent = datos.total_ventas;
        }

// Valor total vendido
        const valorVendido = document.getElementById("valor-total-vendido");

        if (valorVendido) {
            valorVendido.textContent = new Intl.NumberFormat("es-CO", {
                style: "currency",
                currency: "COP",
                maximumFractionDigits: 0
            }).format(datos.valor_total_vendido);
        }

// Ventas sincronizadas
        const ventasSincronizadas =
            document.getElementById("total-sincronizadas");

        if (ventasSincronizadas) {
            ventasSincronizadas.textContent = datos.ventas_sincronizadas;
        }

        console.log("Dashboard actualizado:", datos);

    } catch (error) {

        console.error("Error actualizando dashboard:", error);

    }

}


// REGISTRO DE MERCANCÍA

document.getElementById("formulario-mercancia").addEventListener("submit", async function(event) {

    event.preventDefault();

    const sku = document.getElementById("sku-mercancia").value.trim();
    const nombre = document.getElementById("nombre-mercancia").value.trim();
    const descripcion = document.getElementById("descripcion-mercancia").value.trim();

    const precioTexto = document.getElementById("precio-mercancia").value;
    const cantidad = Number(document.getElementById("cantidad-mercancia").value);

    const mensaje = document.getElementById("mensaje-mercancia");
    const boton = this.querySelector("button[type='submit']");

    if (!sku || !Number.isInteger(cantidad) || cantidad <= 0) {

        mensaje.className = "mensaje-error";
        mensaje.textContent = "Verifica el SKU y la cantidad ingresada.";

        return;
    }

    const datos = {
        sucursal_id: 1,
        sku: sku,
        nombre: nombre || null,
        descripcion: descripcion || null,
        precio: precioTexto === "" ? null : Number(precioTexto),
        cantidad: cantidad
    };

    boton.disabled = true;
    boton.textContent = "Registrando...";

    try {

        const respuesta = await fetch(`${API_URL}/mercancia/entradas`, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(datos)

        });

        const resultado = await respuesta.json();

        if (!respuesta.ok) {
            throw new Error(resultado.detail || "No fue posible registrar la mercancía.");
        }

        mensaje.className = "mensaje-exito";

        mensaje.textContent =
            `${resultado.mensaje} Producto: ${resultado.producto}. ` +
            `Cantidad ingresada: ${resultado.cantidad_ingresada}. ` +
            `Inventario actual: ${resultado.inventario_actual}. ` +
            `Estado: ${resultado.estado}.`;

        this.reset();

        await consultarProductos();
        await consultarInventarios();
        await actualizarDashboard();

    } catch (error) {

        mensaje.className = "mensaje-error";
        mensaje.textContent = error.message;

    } finally {

        boton.disabled = false;
        boton.textContent = "Registrar mercancía";

    }

});


// Verificar conexiones al cargar la aplicación
verificarServidorCentral();

// Comprobar conexiones cada 5 segundos
setInterval(verificarServidorCentral, 5000);



// MÓDULO DE REPORTES

async function consultarReportes() {

    try {

// Consultar información del backend
        const respuesta = await fetch(`${API_URL}/reportes/resumen`);

        if (!respuesta.ok) {
            throw new Error("No fue posible consultar los reportes");
        }

        const datos = await respuesta.json();

        // Actualizar indicadores
        document.getElementById("reporte-total-ventas").textContent =
            datos.total_ventas;

        document.getElementById("reporte-ingresos").textContent =
            new Intl.NumberFormat("es-CO", {
                style: "currency",
                currency: "COP",
                maximumFractionDigits: 0
            }).format(datos.ingresos_generados);

        document.getElementById("reporte-pendientes").textContent =
            datos.ventas_pendientes;

        // Actualizar tabla de inventario
        const tabla = document.getElementById("tabla-reporte-inventario");

        tabla.innerHTML = "";

        datos.inventario.forEach(producto => {

            const fila = document.createElement("tr");

            const valores = [
                producto.sku,
                producto.producto,
                producto.existencias,
                producto.estado
            ];

            valores.forEach(valor => {

                const celda = document.createElement("td");
                celda.textContent = valor;
                fila.appendChild(celda);

            });

            tabla.appendChild(fila);

        });

        console.log("Reportes cargados correctamente:", datos);

    } catch (error) {

        console.error("Error consultando reportes:", error);

        document.getElementById("tabla-reporte-inventario").innerHTML = `
            <tr>
                <td colspan="4">No fue posible cargar los reportes.</td>
            </tr>
        `;

    }
}


actualizarDashboard();



// NAVEGACIÓN AL MÓDULO DE REPORTES

document.getElementById("link-reportes").addEventListener("click", function(event) {

    event.preventDefault();

// Ocultar dashboard principal
    document.querySelector("main > .encabezado").hidden = true;
    document.querySelector("main > .indicadores").hidden = true;
    document.querySelector("main > .actividad").hidden = true;

// Ocultar los demás módulos
    document.getElementById("vista-productos").hidden = true;
    document.getElementById("vista-inventarios").hidden = true;
    document.getElementById("vista-ventas").hidden = true;
    document.getElementById("vista-sincronizacion").hidden = true;

// Mostrar reportes
    document.getElementById("vista-reportes").hidden = false;

// Actualizar menú activo
    document.querySelectorAll(".sidebar nav a").forEach(enlace => {
        enlace.classList.remove("activo");
    });

    this.classList.add("activo");

// Consultar información de reportes
    consultarReportes();

});