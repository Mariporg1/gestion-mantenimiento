// Interfaz web de la aplicación de mantenimiento.
// Solo llama a la API (/api/...) y pinta las respuestas; las reglas de negocio están en el servidor.
"use strict";

// ---------- Listas de valores (las mismas que valida el servidor) ----------

const TIPOS_MAQUINA = ["Prensa", "CNC", "Inyectora", "Compresor", "Otro"];
const CRITICIDADES = ["Alta", "Media", "Baja"];
const ESTADOS_MAQUINA = ["Operativa", "En avería", "Fuera de servicio", "De baja"];
const ROLES = ["Técnico", "Operario", "Responsable"];
const ESPECIALIDADES = ["Mecánica", "Eléctrica", "Electrónica", "Hidráulica", "Neumática"];
const TIPOS_FALLO = ["Mecánico", "Eléctrico", "Electrónico", "Hidráulico", "Neumático", "Software", "Otro"];
const PRIORIDADES = ["Urgente", "Alta", "Media", "Baja"];
const ESTADOS_AVERIA = ["Abierta", "Asignada", "En curso", "Resuelta", "Cerrada"];
const TIPOS_SOLUCION = ["Reparación definitiva", "Provisional", "Sustitución", "Ajuste"];

const vista = document.getElementById("vista");
const zonaAvisos = document.getElementById("avisos");

// ---------- HTML seguro ----------
// Todo dato que llega de la API se escapa al pintarlo, para que un texto como "<script>" no se ejecute.

class Seguro {
  constructor(texto) {
    this.texto = texto;
  }
}

function escapar(texto) {
  return String(texto)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function convertir(valor) {
  if (valor instanceof Seguro) return valor.texto;
  if (Array.isArray(valor)) return valor.map(convertir).join("");
  if (valor === null || valor === undefined || valor === false) return "";
  return escapar(valor);
}

// Plantilla que escapa cada valor que se le interpola: html`<p>${nombre}</p>`.
function html(partes, ...valores) {
  let resultado = partes[0];
  valores.forEach((valor, posicion) => {
    resultado += convertir(valor) + partes[posicion + 1];
  });
  return new Seguro(resultado);
}

// ---------- Llamadas a la API ----------

async function api(ruta, { metodo = "GET", datos } = {}) {
  const opciones = { method: metodo, headers: {} };
  if (datos instanceof FormData) {
    // Un archivo no viaja como JSON: el navegador pone él mismo la cabecera que corresponde.
    opciones.body = datos;
  } else if (datos !== undefined) {
    opciones.headers["Content-Type"] = "application/json";
    opciones.body = JSON.stringify(datos);
  }
  let respuesta;
  try {
    respuesta = await fetch("/api" + ruta, opciones);
  } catch {
    throw new ErrorApi("No hay conexión con el servidor. Comprueba que está arrancado.", 0);
  }
  if (respuesta.status === 204) return null;
  const cuerpo = await respuesta.json().catch(() => null);
  if (!respuesta.ok) {
    const mensaje = cuerpo && cuerpo.detail ? cuerpo.detail : "El servidor no ha podido completar la operación.";
    throw new ErrorApi(mensaje, respuesta.status, cuerpo && cuerpo.campos);
  }
  return cuerpo;
}

class ErrorApi extends Error {
  constructor(mensaje, estado, campos) {
    super(mensaje);
    this.estado = estado;
    this.campos = campos || {};
  }
}

// ---------- Formato ----------

const formatoNumero = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 2 });

function fecha(iso) {
  if (!iso) return "";
  const [dia, hora] = iso.split("T");
  const [anio, mes, diaMes] = dia.split("-");
  const texto = `${diaMes}/${mes}/${anio}`;
  return hora ? `${texto} ${hora.slice(0, 5)}` : texto;
}

function horas(valor) {
  return `${formatoNumero.format(valor || 0)} h`;
}

const formatoEuros = new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR" });

function euros(valor) {
  return formatoEuros.format(valor || 0);
}

function claseDe(valor) {
  return valor
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replaceAll(" ", "-");
}

function marcaEstado(valor, prefijo = "e") {
  return html`<span class="marca-estado ${prefijo}-${claseDe(valor)}">${valor}</span>`;
}

function nombrePersona(persona) {
  return `${persona.nombre} ${persona.apellidos}`;
}

// Fecha y hora actuales en el formato de <input type="datetime-local">.
function ahoraLocal() {
  const ahora = new Date();
  ahora.setMinutes(ahora.getMinutes() - ahora.getTimezoneOffset());
  return ahora.toISOString().slice(0, 16);
}

function hoy() {
  return ahoraLocal().slice(0, 10);
}

// ---------- Pintar vistas ----------

function pintar(contenido) {
  vista.innerHTML = convertir(contenido);
}

function cargando() {
  pintar(html`<div class="esqueleto" aria-busy="true" aria-label="Cargando">
    <span></span><span></span><span></span><span></span><span></span><span></span>
  </div>`);
}

function pintarFallo(error) {
  pintar(html`<div class="fallo" role="alert">
    <strong>No se ha podido cargar esta pantalla</strong>
    <p>${error.message}</p>
    <button class="boton boton--secundario" type="button" data-accion="reintentar">Reintentar</button>
  </div>`);
}

function vacio(texto, enlace, textoEnlace) {
  return html`<div class="vacio">
    <p>${texto}</p>
    ${enlace ? html`<a class="boton boton--secundario" href="${enlace}">${textoEnlace}</a>` : ""}
  </div>`;
}

function cabecera(titulo, { sub, acciones, volver } = {}) {
  return html`
    ${volver ? html`<a class="volver" href="${volver.ruta}">${volver.texto}</a>` : ""}
    <div class="cabecera">
      <div>
        <h1 tabindex="-1" data-titulo>${titulo}</h1>
        ${sub ? html`<p class="cabecera__sub">${sub}</p>` : ""}
      </div>
      ${acciones ? html`<div class="cabecera__acciones">${acciones}</div>` : ""}
    </div>`;
}

function avisar(texto, tipo = "ok") {
  const aviso = document.createElement("p");
  aviso.className = tipo === "error" ? "aviso aviso--error" : "aviso";
  aviso.textContent = texto;
  zonaAvisos.append(aviso);
  setTimeout(() => aviso.remove(), 5000);
}

// ---------- Campos de formulario ----------

function opcionesSelect(opciones, seleccionado, textoVacio) {
  return html`
    ${textoVacio !== undefined ? html`<option value="">${textoVacio}</option>` : ""}
    ${opciones.map((opcion) => {
      const [valor, texto] = Array.isArray(opcion) ? opcion : [opcion, opcion];
      const marcado = String(valor) === String(seleccionado ?? "");
      return html`<option value="${valor}" ${marcado ? html`selected` : ""}>${texto}</option>`;
    })}`;
}

// Crea una etiqueta, su casilla y el hueco del mensaje de error.
function campo({ nombre, etiqueta, tipo = "text", valor, opciones, textoVacio, obligatorio, ayuda, ancho, extra }) {
  const id = `campo-${nombre}`;
  const atributos = html`id="${id}" name="${nombre}" class="entrada" aria-describedby="${id}-error${ayuda ? ` ${id}-ayuda` : ""}" ${obligatorio ? html`required` : ""} ${extra ? new Seguro(extra) : ""}`;
  let control;
  if (tipo === "select") {
    control = html`<select ${atributos}>${opcionesSelect(opciones, valor, textoVacio)}</select>`;
  } else if (tipo === "textarea") {
    control = html`<textarea ${atributos}>${valor ?? ""}</textarea>`;
  } else {
    control = html`<input type="${tipo}" ${atributos} value="${valor ?? ""}">`;
  }
  const clase = ancho ? `campo campo--${ancho}` : "campo";
  return html`<div class="${clase}">
    <label for="${id}">${etiqueta}${obligatorio ? html` <span class="obligatorio" aria-hidden="true">*</span>` : ""}</label>
    ${control}
    ${ayuda ? html`<p class="campo__ayuda" id="${id}-ayuda">${ayuda}</p>` : ""}
    <p class="campo__error" id="${id}-error" hidden></p>
  </div>`;
}

function casilla(nombre, etiqueta, marcado) {
  return html`<label class="casilla"><input type="checkbox" name="${nombre}" ${marcado ? html`checked` : ""}> ${etiqueta}</label>`;
}

// Lee un formulario: los vacíos pasan a null, las casillas a true/false y los data-numero a número.
function leerFormulario(formulario) {
  const datos = {};
  for (const elemento of formulario.elements) {
    if (!elemento.name || elemento.closest("[data-repuesto]")) continue;
    if (elemento.type === "checkbox") {
      datos[elemento.name] = elemento.checked;
    } else if (elemento.value.trim() === "") {
      datos[elemento.name] = null;
    } else if ("numero" in elemento.dataset) {
      datos[elemento.name] = Number(elemento.value);
    } else {
      datos[elemento.name] = elemento.value;
    }
  }
  return datos;
}

function limpiarErrores(formulario) {
  formulario.querySelectorAll(".campo__error").forEach((hueco) => (hueco.hidden = true));
  formulario.querySelectorAll("[aria-invalid]").forEach((control) => control.removeAttribute("aria-invalid"));
}

// Muestra cada error junto a su casilla; si no hay casilla, en un aviso.
function mostrarErrores(formulario, error) {
  let primero = null;
  let sinCasilla = [];
  for (const [nombre, mensaje] of Object.entries(error.campos)) {
    const control = formulario.elements[nombre];
    const hueco = formulario.querySelector(`#campo-${CSS.escape(nombre)}-error`);
    if (control && hueco) {
      hueco.textContent = mensaje.charAt(0).toUpperCase() + mensaje.slice(1);
      hueco.hidden = false;
      control.setAttribute("aria-invalid", "true");
      primero = primero || control;
    } else {
      sinCasilla.push(`${nombre.replaceAll("_", " ")}: ${mensaje}`);
    }
  }
  if (primero) primero.focus();
  if (!Object.keys(error.campos).length) avisar(error.message, "error");
  else if (sinCasilla.length) avisar(sinCasilla.join("; "), "error");
}

// Envía un formulario: bloquea el botón, llama a la API y muestra los errores si los hay.
function alEnviar(formulario, enviar) {
  formulario.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const boton = formulario.querySelector("[type=submit]");
    limpiarErrores(formulario);
    boton.disabled = true;
    boton.setAttribute("aria-busy", "true");
    try {
      await enviar(leerFormulario(formulario));
    } catch (error) {
      if (error instanceof ErrorApi) mostrarErrores(formulario, error);
      else throw error;
    } finally {
      boton.disabled = false;
      boton.removeAttribute("aria-busy");
    }
  });
}

// ---------- Rutas ----------
// La pantalla y sus filtros viven en la dirección (#/averias?estado=Abierta), así se pueden compartir.

function leerRuta() {
  const [camino, consulta = ""] = location.hash.replace(/^#\/?/, "").split("?");
  return { partes: camino.split("/").filter(Boolean), parametros: new URLSearchParams(consulta) };
}

function irA(ruta) {
  if (location.hash === ruta) mostrarRuta();
  else location.hash = ruta;
}

function cambiarParametros(parametros) {
  const limpios = new URLSearchParams();
  for (const [clave, valor] of Object.entries(parametros)) {
    if (valor !== null && valor !== "" && valor !== false) limpios.set(clave, valor);
  }
  const { partes } = leerRuta();
  const consulta = limpios.toString();
  irA(`#/${partes.join("/")}${consulta ? "?" + consulta : ""}`);
}

const RUTAS = [
  { patron: [], pantalla: pantallaInicio, seccion: "inicio" },
  { patron: ["averias"], pantalla: pantallaAverias, seccion: "averias" },
  { patron: ["averias", "nueva"], pantalla: pantallaNuevaAveria, seccion: "averias" },
  { patron: ["averias", ":id"], pantalla: pantallaFichaAveria, seccion: "averias" },
  { patron: ["averias", ":id", "corregir"], pantalla: pantallaCorregirAveria, seccion: "averias" },
  { patron: ["maquinas"], pantalla: pantallaMaquinas, seccion: "maquinas" },
  { patron: ["maquinas", "nueva"], pantalla: pantallaFormularioMaquina, seccion: "maquinas" },
  { patron: ["maquinas", ":id"], pantalla: pantallaFichaMaquina, seccion: "maquinas" },
  { patron: ["maquinas", ":id", "editar"], pantalla: pantallaFormularioMaquina, seccion: "maquinas" },
  { patron: ["personas"], pantalla: pantallaPersonas, seccion: "personas" },
  { patron: ["personas", "nueva"], pantalla: pantallaFormularioPersona, seccion: "personas" },
  { patron: ["personas", ":id", "editar"], pantalla: pantallaFormularioPersona, seccion: "personas" },
  { patron: ["historico"], pantalla: pantallaHistorico, seccion: "historico" },
  { patron: ["indicadores"], pantalla: pantallaIndicadores, seccion: "indicadores" },
];

// Busca la ruta cuyo patrón encaja; ":id" acepta solo números.
function buscarRuta(partes) {
  for (const ruta of RUTAS) {
    if (ruta.patron.length !== partes.length) continue;
    const id = {};
    const encaja = ruta.patron.every((trozo, posicion) => {
      if (trozo === ":id") {
        id.valor = Number(partes[posicion]);
        return /^\d+$/.test(partes[posicion]);
      }
      return trozo === partes[posicion];
    });
    if (encaja) return { ...ruta, id: id.valor };
  }
  return null;
}

async function mostrarRuta() {
  const { partes, parametros } = leerRuta();
  const ruta = buscarRuta(partes);
  document.body.dataset.ruta = ruta ? ruta.seccion : "otra";
  marcarMenu(ruta ? ruta.seccion : "");
  if (!ruta) {
    pintar(html`${cabecera("Esta pantalla no existe")}${vacio("La dirección no corresponde a ninguna pantalla.", "#/averias", "Ir a las averías")}`);
    return;
  }
  cargando();
  try {
    await ruta.pantalla({ id: ruta.id, parametros, partes });
    const titulo = vista.querySelector("[data-titulo]");
    if (titulo && ruta.seccion !== "inicio") titulo.focus({ preventScroll: true });
    window.scrollTo({ top: 0 });
  } catch (error) {
    if (!(error instanceof ErrorApi)) console.error(error);
    pintarFallo(error);
  }
}

function marcarMenu(seccion) {
  document.querySelectorAll("[data-menu] a").forEach((enlace) => {
    const actual = enlace.getAttribute("href") === `#/${seccion}`;
    if (actual) enlace.setAttribute("aria-current", "page");
    else enlace.removeAttribute("aria-current");
  });
  const menu = document.querySelector(".menu__movil");
  if (menu) menu.open = false;
}

// ---------- Inicio ----------

async function pantallaInicio() {
  const [averias, maquinas] = await Promise.all([api("/averias"), api("/maquinas")]);
  const pendientes = averias.filter((averia) => ["Abierta", "Asignada", "En curso"].includes(averia.estado));
  const sinAsignar = pendientes.filter((averia) => averia.estado === "Abierta").length;
  const urgentes = pendientes.filter((averia) => averia.prioridad === "Urgente").length;
  const paradas = maquinas.filter((maquina) => maquina.estado === "En avería").length;
  const porValidar = averias.filter((averia) => averia.estado === "Resuelta").length;

  pintar(html`
    <section aria-labelledby="planta-titulo">
      <h2 id="planta-titulo" class="visually-hidden">Estado de la planta</h2>
      <div class="planta">
        ${datoPlanta(pendientes.length, "averías pendientes", "#/averias?pendientes=1")}
        ${datoPlanta(sinAsignar, "sin técnico asignado", "#/averias?estado=Abierta", sinAsignar > 0)}
        ${datoPlanta(urgentes, "urgentes por resolver", "#/averias?prioridad=Urgente&pendientes=1", urgentes > 0)}
        ${datoPlanta(paradas, "máquinas paradas", "#/maquinas?estado=En%20aver%C3%ADa", paradas > 0)}
        ${datoPlanta(porValidar, "resueltas por validar", "#/averias?estado=Resuelta")}
      </div>
    </section>
    <section class="seccion" aria-labelledby="ultimas-titulo">
      <div class="cabecera">
        <h2 id="ultimas-titulo">Pendientes, de la más reciente a la más antigua</h2>
        <a class="boton boton--secundario boton--compacto" href="#/averias">Todas las averías</a>
      </div>
      ${pendientes.length
        ? tablaAverias(pendientes.slice(0, 8))
        : vacio("No hay averías pendientes. Cuando alguien abra una, aparecerá aquí.", "#/averias/nueva", "Abrir una avería")}
    </section>`);
}

function datoPlanta(cifra, etiqueta, enlace, aviso) {
  return html`<a class="planta__dato ${aviso ? "planta__dato--aviso" : ""}" href="${enlace}">
    <span class="planta__cifra">${cifra}</span>
    <span class="planta__etiqueta">${etiqueta}</span>
  </a>`;
}

// ---------- Averías: listado ----------

function tablaAverias(averias, { conMaquina = true } = {}) {
  return html`<div class="tabla-marco"><table class="tabla">
    <thead><tr>
      <th scope="col">Número</th><th scope="col">Avería</th>
      ${conMaquina ? html`<th scope="col">Máquina</th>` : ""}
      <th scope="col">Prioridad</th><th scope="col">Estado</th><th scope="col">Técnico</th>
      <th scope="col">Detectada</th><th scope="col" class="derecha">Horas</th>
    </tr></thead>
    <tbody>
      ${averias.map((averia) => html`<tr data-enlace="#/averias/${averia.id}">
        <td class="mono">${averia.numero}</td>
        <td class="col-titulo"><a href="#/averias/${averia.id}">${averia.titulo}</a>${averia.maquina_parada ? html`<br><span class="apagado">Máquina parada</span>` : ""}</td>
        ${conMaquina ? html`<td><span class="mono">${averia.maquina_codigo}</span><br><span class="apagado">${averia.maquina_nombre}</span></td>` : ""}
        <td>${marcaEstado(averia.prioridad, "p")}</td>
        <td>${marcaEstado(averia.estado)}</td>
        <td>${averia.tecnico || html`<span class="apagado">Sin asignar</span>`}</td>
        <td class="mono">${fecha(averia.fecha_deteccion)}</td>
        <td class="mono derecha">${horas(averia.horas_totales)}</td>
      </tr>`)}
    </tbody>
  </table></div>`;
}

async function pantallaAverias({ parametros }) {
  const filtros = {
    estado: parametros.get("estado"),
    prioridad: parametros.get("prioridad"),
    maquina_id: parametros.get("maquina_id"),
  };
  const soloPendientes = parametros.get("pendientes") === "1";
  const consulta = new URLSearchParams(Object.entries(filtros).filter(([, valor]) => valor)).toString();
  const [averias, maquinas] = await Promise.all([api(`/averias?${consulta}`), api("/maquinas")]);
  const lista = soloPendientes ? averias.filter((averia) => ["Abierta", "Asignada", "En curso"].includes(averia.estado)) : averias;
  const hayFiltros = soloPendientes || Object.values(filtros).some(Boolean);

  pintar(html`
    ${cabecera("Averías", {
      sub: `${lista.length} ${lista.length === 1 ? "avería" : "averías"}${hayFiltros ? " con estos filtros" : ""}`,
      acciones: html`<a class="boton boton--principal" href="#/averias/nueva">Abrir avería</a>`,
    })}
    <form class="filtros" id="filtros" aria-label="Filtrar averías">
      ${campo({ nombre: "estado", etiqueta: "Estado", tipo: "select", opciones: ESTADOS_AVERIA, valor: filtros.estado, textoVacio: "Todos" })}
      ${campo({ nombre: "prioridad", etiqueta: "Prioridad", tipo: "select", opciones: PRIORIDADES, valor: filtros.prioridad, textoVacio: "Todas" })}
      ${campo({ nombre: "maquina_id", etiqueta: "Máquina", tipo: "select", opciones: maquinas.map((maquina) => [maquina.id, `${maquina.codigo}, ${maquina.nombre}`]), valor: filtros.maquina_id, textoVacio: "Todas" })}
      ${casilla("pendientes", "Solo pendientes", soloPendientes)}
      ${hayFiltros ? html`<a class="boton boton--texto" href="#/averias">Quitar filtros</a>` : ""}
    </form>
    ${lista.length
      ? tablaAverias(lista)
      : hayFiltros
        ? vacio("Ninguna avería cumple estos filtros.", "#/averias", "Quitar filtros")
        : vacio("Todavía no se ha registrado ninguna avería.", "#/averias/nueva", "Abrir la primera")}`);

  // Cada cambio de filtro actualiza la dirección y vuelve a cargar la lista.
  document.getElementById("filtros").addEventListener("change", (evento) => {
    const datos = leerFormulario(evento.currentTarget);
    cambiarParametros({ ...datos, pendientes: datos.pendientes ? "1" : null });
  });
}

// ---------- Averías: alta ----------

async function pantallaNuevaAveria({ parametros }) {
  const [maquinas, personas] = await Promise.all([api("/maquinas"), api("/personas?activo=true")]);
  const disponibles = maquinas.filter((maquina) => maquina.estado !== "De baja");
  if (!disponibles.length || !personas.length) {
    pintar(html`${cabecera("Abrir una avería", { volver: { ruta: "#/averias", texto: "Volver a las averías" } })}
      ${vacio("Para abrir una avería hace falta al menos una máquina en servicio y una persona activa.", !disponibles.length ? "#/maquinas/nueva" : "#/personas/nueva", !disponibles.length ? "Dar de alta una máquina" : "Dar de alta una persona")}`);
    return;
  }

  pintar(html`
    ${cabecera("Abrir una avería", {
      sub: "Describe lo que le pasa a la máquina con tus palabras. El técnico lo leerá antes de ir.",
      volver: { ruta: "#/averias", texto: "Volver a las averías" },
    })}
    <div class="ficha">
    <form class="formulario" id="formulario" novalidate>
      ${campo({ nombre: "maquina_id", etiqueta: "Máquina", tipo: "select", obligatorio: true, textoVacio: "Elige la máquina", valor: parametros.get("maquina_id"), opciones: disponibles.map((maquina) => [maquina.id, `${maquina.codigo}, ${maquina.nombre}${maquina.ubicacion ? ` (${maquina.ubicacion})` : ""}`]), extra: 'data-numero' })}
      ${campo({ nombre: "reportada_por_id", etiqueta: "Quién la detecta", tipo: "select", obligatorio: true, textoVacio: "Elige la persona", opciones: personas.map((persona) => [persona.id, `${nombrePersona(persona)} (${persona.rol})`]), extra: 'data-numero' })}
      ${campo({ nombre: "titulo", etiqueta: "Resumen del problema", obligatorio: true, ancho: "ancho", ayuda: "Una línea, por ejemplo: «La prensa no sube»." })}
      ${campo({ nombre: "sintoma", etiqueta: "Qué le ocurre", tipo: "textarea", obligatorio: true, ancho: "ancho", ayuda: "Ruidos, olores, avisos en pantalla, desde cuándo pasa…" })}
      ${campo({ nombre: "tipo_fallo", etiqueta: "Tipo de fallo", tipo: "select", obligatorio: true, opciones: TIPOS_FALLO, textoVacio: "Elige el tipo", ancho: "tercio" })}
      ${campo({ nombre: "prioridad", etiqueta: "Prioridad", tipo: "select", obligatorio: true, opciones: PRIORIDADES, valor: "Media", ancho: "tercio" })}
      ${campo({ nombre: "fecha_deteccion", etiqueta: "Detectada el", tipo: "datetime-local", obligatorio: true, valor: ahoraLocal(), ancho: "tercio", extra: `max="${ahoraLocal()}"` })}
      <div class="campo campo--ancho">${casilla("maquina_parada", "La máquina está parada", false)}
        <p class="campo__ayuda">Si está parada, pasará a «En avería» hasta que se resuelva.</p></div>
      ${campoRelacionada()}
      <div class="formulario__pie">
        <button class="boton boton--principal" type="submit">Abrir la avería</button>
        <a class="boton boton--secundario" href="#/averias">Cancelar</a>
      </div>
    </form>
    <aside class="panel sugerencias" aria-labelledby="sugerencias-titulo">
      <h2 id="sugerencias-titulo">¿Ha pasado antes?</h2>
      <div id="sugerencias" aria-live="polite"><p>Elige la máquina para ver averías parecidas ya resueltas y cómo se solucionaron.</p></div>
    </aside>
    </div>`);

  // La lista de averías anteriores depende de la máquina elegida.
  const formulario = document.getElementById("formulario");
  const elegirMaquina = formulario.elements.maquina_id;
  elegirMaquina.addEventListener("change", () => rellenarRelacionadas(formulario, elegirMaquina.value));
  rellenarRelacionadas(formulario, elegirMaquina.value);
  activarSugerencias(formulario);

  alEnviar(formulario, async (datos) => {
    const averia = await api("/averias", { metodo: "POST", datos });
    avisar(`Avería ${averia.numero} abierta.`);
    irA(`#/averias/${averia.id}`);
  });
}

// ---------- Averías: ficha ----------

async function pantallaFichaAveria({ id }) {
  const averia = await api(`/averias/${id}`);
  const [imputaciones, adjuntos, tecnicos, responsables] = await Promise.all([
    api(`/averias/${id}/imputaciones`),
    api(`/averias/${id}/adjuntos`),
    api("/personas?rol=T%C3%A9cnico&activo=true"),
    api("/personas?rol=Responsable&activo=true"),
  ]);
  const admiteHoras = ["Asignada", "En curso"].includes(averia.estado);

  pintar(html`
    ${cabecera(averia.titulo, {
      sub: html`<span class="mono">${averia.numero}</span> &nbsp; ${marcaEstado(averia.estado)} &nbsp; ${marcaEstado(averia.prioridad, "p")}`,
      volver: { ruta: "#/averias", texto: "Volver a las averías" },
      acciones: averia.estado !== "Cerrada"
        ? html`${botonDeshacer(averia)}<a class="boton boton--secundario" href="#/averias/${averia.id}/corregir">Corregir datos</a>`
        : "",
    })}
    ${recorrido(averia.estado)}
    <div class="ficha">
      <div>
        <dl class="datos">
          <div><dt>Máquina</dt><dd><a href="#/maquinas/${averia.maquina_id}"><span class="mono">${averia.maquina_codigo}</span> ${averia.maquina_nombre}</a></dd></div>
          <div><dt>Detectada por</dt><dd>${averia.reportada_por}</dd></div>
          <div><dt>Detectada el</dt><dd class="mono">${fecha(averia.fecha_deteccion)}</dd></div>
          <div><dt>Tipo de fallo</dt><dd>${averia.tipo_fallo}</dd></div>
          <div><dt>Máquina parada</dt><dd>${averia.maquina_parada ? "Sí" : "No"}</dd></div>
          <div><dt>Técnico</dt><dd>${averia.tecnico || html`<span class="apagado">Sin asignar</span>`}</dd></div>
          <div><dt>Horas imputadas</dt><dd class="mono">${horas(averia.horas_totales)}</dd></div>
          ${datoCoste(averia)}
          ${averia.tiempo_parada_horas !== null ? html`<div><dt>Tiempo de parada</dt><dd class="mono">${horas(averia.tiempo_parada_horas)}</dd></div>` : ""}
          ${averia.averia_relacionada_id ? html`<div><dt>Relacionada con</dt><dd>${enlaceAveria(averia.averia_relacionada_id, averia.averia_relacionada_numero)}</dd></div>` : ""}
          ${averia.posteriores.length ? html`<div><dt>Se ha repetido en</dt><dd>${averia.posteriores.map((posterior, posicion) => html`${posicion ? ", " : ""}${enlaceAveria(posterior.id, posterior.numero)}`)}</dd></div>` : ""}
        </dl>
        <div class="texto-largo"><h3>Qué le ocurre</h3><p>${averia.sintoma}</p></div>
        ${averia.causa_raiz ? bloqueSolucion(averia) : ""}
        ${seccionHoras(averia, imputaciones, admiteHoras)}
        ${seccionAdjuntos(averia, adjuntos)}
      </div>
      <aside class="panel" aria-labelledby="panel-titulo">${panelAcciones(averia, tecnicos, responsables)}</aside>
    </div>`);

  activarFichaAveria(averia);
}

async function pantallaCorregirAveria({ id }) {
  const averia = await api(`/averias/${id}`);
  const ficha = `#/averias/${id}`;
  if (averia.estado === "Cerrada") {
    pintar(html`${cabecera("Esta avería ya está cerrada", { volver: { ruta: ficha, texto: "Volver a la avería" } })}
      ${vacio("Un responsable la validó, así que sus datos ya no cambian.", ficha, "Volver a la avería")}`);
    return;
  }

  pintar(html`
    ${cabecera(`Corregir ${averia.numero}`, {
      sub: "Arregla lo que se apuntó mal al abrirla. La máquina, quién la detectó y cuándo no cambian.",
      volver: { ruta: ficha, texto: "Volver a la avería" },
    })}
    <form class="formulario" id="formulario" novalidate>
      ${campo({ nombre: "titulo", etiqueta: "Resumen del problema", obligatorio: true, valor: averia.titulo, ancho: "ancho" })}
      ${campo({ nombre: "sintoma", etiqueta: "Qué le ocurre", tipo: "textarea", obligatorio: true, valor: averia.sintoma, ancho: "ancho" })}
      ${campo({ nombre: "tipo_fallo", etiqueta: "Tipo de fallo", tipo: "select", obligatorio: true, opciones: TIPOS_FALLO, valor: averia.tipo_fallo })}
      ${campo({ nombre: "prioridad", etiqueta: "Prioridad", tipo: "select", obligatorio: true, opciones: PRIORIDADES, valor: averia.prioridad })}
      <div class="campo campo--ancho">${casilla("maquina_parada", "La máquina está parada", averia.maquina_parada)}
        <p class="campo__ayuda">Si lo cambias, el estado de la máquina se actualiza solo.</p></div>
      ${campoRelacionada()}
      <div class="formulario__pie">
        <button class="boton boton--principal" type="submit">Guardar la corrección</button>
        <a class="boton boton--secundario" href="${ficha}">Cancelar</a>
      </div>
    </form>`);

  const formulario = document.getElementById("formulario");
  rellenarRelacionadas(formulario, averia.maquina_id, averia);

  alEnviar(formulario, async (datos) => {
    await api(`/averias/${id}`, { metodo: "PUT", datos });
    avisar("Datos corregidos.");
    irA(ficha);
  });
}

// ---------- Sugerencia de soluciones ----------
// Mientras se describe la avería, busca averías resueltas parecidas de la misma máquina o tipo.

function activarSugerencias(formulario) {
  const zona = document.getElementById("sugerencias");
  let espera = null;
  let ultimaPeticion = 0;

  async function actualizar() {
    const datos = leerFormulario(formulario);
    if (!datos.maquina_id) return;
    const parametros = new URLSearchParams({ maquina_id: datos.maquina_id });
    parametros.set("texto", `${datos.titulo || ""} ${datos.sintoma || ""}`.trim());
    if (datos.tipo_fallo) parametros.set("tipo_fallo", datos.tipo_fallo);
    // Si llegan dos respuestas desordenadas, solo se pinta la de la última petición.
    const estaPeticion = ++ultimaPeticion;
    try {
      const sugerencias = await api(`/averias/sugerencias?${parametros}`);
      if (estaPeticion === ultimaPeticion) zona.innerHTML = convertir(pintarSugerencias(sugerencias));
    } catch (error) {
      if (estaPeticion === ultimaPeticion) zona.innerHTML = convertir(html`<p>${error.message}</p>`);
    }
  }

  // Al escribir se espera a que la persona pare un momento, para no consultar en cada tecla.
  formulario.addEventListener("input", (evento) => {
    if (!["titulo", "sintoma"].includes(evento.target.name)) return;
    clearTimeout(espera);
    espera = setTimeout(actualizar, 400);
  });
  formulario.addEventListener("change", (evento) => {
    if (["maquina_id", "tipo_fallo"].includes(evento.target.name)) actualizar();
  });
  zona.addEventListener("click", (evento) => {
    const boton = evento.target.closest("[data-enlazar]");
    if (!boton) return;
    formulario.elements.averia_relacionada_id.value = boton.dataset.enlazar;
    avisar(`Enlazada con ${boton.dataset.numero}.`);
  });
  actualizar();
}

function pintarSugerencias(sugerencias) {
  if (!sugerencias.length) {
    return html`<p>No hay averías resueltas en esta máquina ni en otras del mismo tipo.</p>`;
  }
  return html`<p>Las más parecidas primero. Revisa si alguna solución te sirve.</p>
    <ol class="sugerencias__lista">${sugerencias.map((averia) => html`<li>
      <p class="sugerencias__meta"><span class="mono">${averia.numero}</span>
        ${averia.misma_maquina ? html`<span class="marca-estado e-en-curso">Esta máquina</span>` : html`<span>${averia.maquina_codigo}</span>`}</p>
      <h3>${averia.titulo}</h3>
      <dl>
        <dt>Causa</dt><dd>${averia.causa_raiz}</dd>
        <dt>Solución</dt><dd>${averia.solucion}</dd>
      </dl>
      ${averia.palabras_en_comun.length ? html`<p class="campo__ayuda">Coincide en: ${averia.palabras_en_comun.join(", ")}</p>` : ""}
      ${averia.misma_maquina ? html`<button class="boton boton--texto" type="button" data-enlazar="${averia.id}" data-numero="${averia.numero}">Es el mismo fallo: enlazar</button>` : ""}
    </li>`)}</ol>`;
}

// Coste total con su desglose, y aviso si falta algún coste/hora o precio de repuesto.
function datoCoste(averia) {
  const avisos = [];
  if (averia.horas_sin_coste > 0) avisos.push(`${horas(averia.horas_sin_coste)} sin coste por hora`);
  if (averia.repuestos_sin_precio > 0) {
    avisos.push(`${averia.repuestos_sin_precio} ${averia.repuestos_sin_precio === 1 ? "repuesto" : "repuestos"} sin precio`);
  }
  return html`<div><dt>Coste</dt><dd>
    <span class="mono">${euros(averia.coste_total)}</span>
    <span class="campo__ayuda desglose">Mano de obra ${euros(averia.coste_mano_obra)}, repuestos ${euros(averia.coste_repuestos)}</span>
    ${avisos.length ? html`<span class="campo__ayuda aviso-coste">Incompleto: ${avisos.join(" y ")}</span>` : ""}
  </dd></div>`;
}

function enlaceAveria(id, numero) {
  return html`<a class="mono" href="#/averias/${id}">${numero}</a>`;
}

// Desplegable de la avería anterior relacionada; sus opciones se cargan según la máquina.
function campoRelacionada() {
  return campo({
    nombre: "averia_relacionada_id",
    etiqueta: "Avería anterior relacionada (opcional)",
    tipo: "select",
    opciones: [],
    textoVacio: "Ninguna",
    ancho: "ancho",
    ayuda: "Si es un fallo que ya pasó antes en esta máquina, enlázalo con aquella avería.",
    extra: "data-numero",
  });
}

// Carga las averías anteriores de la máquina. Al corregir, solo las anteriores a la propia avería.
async function rellenarRelacionadas(formulario, idMaquina, averiaPropia) {
  const desplegable = formulario.elements.averia_relacionada_id;
  const seleccionada = averiaPropia ? averiaPropia.averia_relacionada_id : null;
  let anteriores = [];
  if (idMaquina) {
    try {
      anteriores = await api(`/averias?maquina_id=${idMaquina}`);
    } catch (error) {
      avisar(error.message, "error");
    }
  }
  if (averiaPropia) anteriores = anteriores.filter((averia) => averia.id < averiaPropia.id);
  desplegable.innerHTML = convertir(opcionesSelect(
    anteriores.map((averia) => [averia.id, `${averia.numero}, ${averia.titulo} (${averia.estado.toLowerCase()})`]),
    seleccionada,
    anteriores.length ? "Ninguna" : idMaquina ? "Esta máquina no tiene averías anteriores" : "Elige primero la máquina",
  ));
  desplegable.disabled = !anteriores.length;
}

function recorrido(estado) {
  const posicion = ESTADOS_AVERIA.indexOf(estado);
  return html`<ol class="recorrido" aria-label="Recorrido de la avería">
    ${ESTADOS_AVERIA.map((paso, indice) => {
      const clase = indice < posicion ? "hecho" : indice === posicion ? "actual" : "";
      return html`<li class="${clase}" ${indice === posicion ? html`aria-current="step"` : ""}><span>${paso}</span></li>`;
    })}
  </ol>`;
}

function bloqueSolucion(averia) {
  return html`<section class="solucion" aria-labelledby="solucion-titulo">
    <h2 id="solucion-titulo">Cómo se resolvió</h2>
    <div class="texto-largo"><h3>Causa raíz</h3><p>${averia.causa_raiz}</p></div>
    <div class="texto-largo"><h3>Solución aplicada</h3><p>${averia.solucion}</p></div>
    ${averia.tipo_solucion ? html`<div class="texto-largo"><h3>Tipo de solución</h3><p>${averia.tipo_solucion}</p></div>` : ""}
    ${averia.repuestos.length ? html`<div class="texto-largo"><h3>Repuestos</h3><p>${averia.repuestos.map(lineaRepuesto).join("\n")}</p></div>` : ""}
    ${averia.recomendacion_preventiva ? html`<div class="texto-largo"><h3>Para que no se repita</h3><p>${averia.recomendacion_preventiva}</p></div>` : ""}
    ${averia.fecha_resolucion ? html`<div class="texto-largo"><h3>Resuelta el</h3><p class="mono">${fecha(averia.fecha_resolucion)}</p></div>` : ""}
    ${averia.validada_por ? html`<div class="texto-largo"><h3>Validada</h3><p>${averia.validada_por}, <span class="mono">${fecha(averia.fecha_cierre)}</span></p></div>` : ""}
  </section>`;
}

function lineaRepuesto(repuesto) {
  const texto = `${repuesto.cantidad} × ${repuesto.referencia}`;
  if (repuesto.precio_unitario === null) return `${texto}, sin precio`;
  return `${texto} a ${euros(repuesto.precio_unitario)}: ${euros(repuesto.cantidad * repuesto.precio_unitario)}`;
}

function opcionesPersonas(personas) {
  return personas.map((persona) => [persona.id, nombrePersona(persona)]);
}

function selectorPersona(nombre, etiqueta, personas, valor) {
  return campo({ nombre, etiqueta, tipo: "select", obligatorio: true, opciones: opcionesPersonas(personas), textoVacio: "Elige una persona", valor, extra: "data-numero" });
}

// Estado al que vuelve la avería al deshacer el último paso (el servidor tiene la misma regla).
const ESTADO_ANTERIOR = { Asignada: "Abierta", "En curso": "Asignada", Resuelta: "En curso" };

// Botón para deshacer el último paso; va arriba, junto a «Corregir datos», para que siempre se vea.
function botonDeshacer(averia) {
  const anterior = ESTADO_ANTERIOR[averia.estado];
  if (!anterior) return "";
  return html`<button class="boton boton--secundario" type="button" data-accion="deshacer" data-anterior="${anterior}">Volver a «${anterior}»</button>`;
}

// El panel lateral solo ofrece las acciones que permite el estado actual.
function panelAcciones(averia, tecnicos, responsables) {
  const sinTecnicos = html`<p>No hay técnicos activos. <a href="#/personas/nueva">Da de alta uno</a> para poder asignarla.</p>`;
  const sinResponsables = html`<p>No hay responsables activos. <a href="#/personas/nueva">Da de alta uno</a> para poder validarla.</p>`;
  const asignar = (textoBoton) => tecnicos.length
    ? html`<form data-accion="asignar" novalidate>${selectorPersona("tecnico_id", "Técnico", tecnicos, averia.tecnico_id)}<button class="boton boton--${averia.estado === "Abierta" ? "principal" : "secundario"}" type="submit">${textoBoton}</button></form>`
    : sinTecnicos;

  switch (averia.estado) {
    case "Abierta":
      return html`<h2 id="panel-titulo">Asignar un técnico</h2>
        <p>Nadie la tiene todavía a su cargo.</p>${asignar("Asignar")}`;
    case "Asignada":
      return html`<h2 id="panel-titulo">Empezar el trabajo</h2>
        <p>Cuando el técnico se ponga con ella, márcala en curso.</p>
        <button class="boton boton--principal" type="button" data-accion="iniciar">Marcar en curso</button>
        <hr class="panel__separador">${asignar("Cambiar de técnico")}`;
    case "En curso":
      return html`<h2 id="panel-titulo">Resolver la avería</h2>
        <p>La causa y la solución son obligatorias: es lo que leerá quien tenga este fallo la próxima vez.</p>
        <form data-accion="resolver" novalidate>
          ${campo({ nombre: "causa_raiz", etiqueta: "Causa raíz", tipo: "textarea", obligatorio: true, ayuda: "Por qué ha fallado, no solo qué ha fallado." })}
          ${campo({ nombre: "solucion", etiqueta: "Solución aplicada", tipo: "textarea", obligatorio: true, ayuda: "Los pasos que se siguieron." })}
          ${campo({ nombre: "tipo_solucion", etiqueta: "Tipo de solución", tipo: "select", opciones: TIPOS_SOLUCION, textoVacio: "Sin indicar" })}
          ${campo({ nombre: "recomendacion_preventiva", etiqueta: "Recomendación preventiva", tipo: "textarea" })}
          <fieldset class="campo grupo">
            <legend class="campo__etiqueta">Repuestos sustituidos</legend>
            <div class="repuestos" data-repuestos></div>
            <button class="boton boton--texto" type="button" data-accion="anadir-repuesto">Añadir repuesto</button>
          </fieldset>
          <button class="boton boton--principal" type="submit">Dar por resuelta</button>
        </form>
        <hr class="panel__separador">${asignar("Pasar a otro técnico")}`;
    case "Resuelta":
      return html`<h2 id="panel-titulo">Validar la solución</h2>
        <p>Un responsable la cierra si la solución es correcta, o la devuelve al técnico si no lo es.</p>
        ${responsables.length
          ? html`<form data-accion="validar" novalidate>${selectorPersona("responsable_id", "Responsable", responsables)}
              <button class="boton boton--principal" type="submit" value="cerrar">Cerrar la avería</button>
              <button class="boton boton--secundario" type="submit" value="devolver">Devolver al técnico</button></form>`
          : sinResponsables}`;
    default:
      return html`<h2 id="panel-titulo">Avería cerrada</h2>
        <p>Validada por ${averia.validada_por}. Queda en el histórico para consultarla cuando vuelva a pasar algo parecido.</p>
        <a class="boton boton--secundario" href="#/historico?maquina_id=${averia.maquina_id}">Ver el histórico de la máquina</a>`;
  }
}

function seccionHoras(averia, imputaciones, admiteHoras) {
  return html`<section class="seccion" aria-labelledby="horas-titulo">
    <h2 id="horas-titulo">Horas de trabajo</h2>
    ${imputaciones.length
      ? html`<div class="tabla-marco"><table class="tabla">
          <thead><tr><th scope="col">Fecha</th><th scope="col">Técnico</th><th scope="col">Trabajo hecho</th><th scope="col" class="derecha">Coste</th><th scope="col" class="derecha">Horas</th>${admiteHoras ? html`<th scope="col"><span class="visually-hidden">Acciones</span></th>` : ""}</tr></thead>
          <tbody>${imputaciones.map((linea) => html`<tr>
            <td class="mono">${fecha(linea.fecha)}</td><td>${linea.tecnico}</td><td>${linea.descripcion}</td>
            <td class="mono derecha">${linea.coste === null ? "Sin tarifa" : euros(linea.coste)}</td>
            <td class="mono derecha">${horas(linea.horas)}</td>
            ${admiteHoras ? html`<td class="derecha"><button class="boton boton--texto" type="button" data-accion="borrar-horas" data-id="${linea.id}">Borrar</button></td>` : ""}
          </tr>`)}</tbody>
          <tfoot><tr><td colspan="3">Total</td><td class="mono derecha">${euros(averia.coste_mano_obra)}</td><td class="mono derecha">${horas(averia.horas_totales)}</td>${admiteHoras ? html`<td></td>` : ""}</tr></tfoot>
        </table></div>`
      : html`<p class="apagado">Todavía no hay horas imputadas.</p>`}
    ${admiteHoras
      ? html`<form class="formulario formulario--horas" data-accion="imputar" novalidate>
          <input type="hidden" name="tecnico_id" value="${averia.tecnico_id}" data-numero>
          <div class="campo campo--tercio"><span class="campo__etiqueta">Técnico</span><span class="dato-fijo">${averia.tecnico}</span>
            <p class="campo__ayuda">Solo el técnico asignado imputa horas en su avería.</p></div>
          ${campo({ nombre: "fecha", etiqueta: "Fecha", tipo: "date", obligatorio: true, valor: hoy(), ancho: "tercio", extra: `min="${averia.fecha_deteccion.slice(0, 10)}" max="${hoy()}"` })}
          ${campo({ nombre: "horas", etiqueta: "Horas", tipo: "number", obligatorio: true, ayuda: "En tramos de 0,25 h.", ancho: "tercio", extra: 'data-numero step="0.25" min="0.25" max="24" inputmode="decimal"' })}
          ${campo({ nombre: "descripcion", etiqueta: "Trabajo hecho", obligatorio: true, ancho: "ancho" })}
          <div class="formulario__pie"><button class="boton boton--secundario" type="submit">Imputar horas</button></div>
        </form>`
      : ""}
    ${!admiteHoras && averia.estado === "Abierta" ? html`<p class="campo__ayuda">Las horas se imputan cuando la avería tiene un técnico asignado.</p>` : ""}
  </section>`;
}

function seccionAdjuntos(averia, adjuntos) {
  const editable = averia.estado !== "Cerrada";
  return html`<section class="seccion" aria-labelledby="adjuntos-titulo">
    <h2 id="adjuntos-titulo">Fotos y documentos</h2>
    ${adjuntos.length
      ? html`<ul class="adjuntos">${adjuntos.map((adjunto) => tarjetaAdjunto(averia, adjunto, editable))}</ul>`
      : html`<p class="apagado">Todavía no hay archivos.</p>`}
    ${editable
      ? html`<form class="formulario" data-accion="adjuntar" novalidate>
          ${campo({ nombre: "archivo", etiqueta: "Añadir un archivo", tipo: "file", obligatorio: true, ayuda: "Foto JPG o PNG, o documento PDF, de hasta 10 MB.", ancho: "ancho", extra: 'accept="image/jpeg,image/png,application/pdf"' })}
          <div class="formulario__pie"><button class="boton boton--secundario" type="submit">Adjuntar</button></div>
        </form>`
      : ""}
  </section>`;
}

function tarjetaAdjunto(averia, adjunto, editable) {
  const enlace = `/api/averias/${averia.id}/adjuntos/${adjunto.id}`;
  return html`<li class="adjunto">
    <a href="${enlace}" target="_blank" rel="noopener">
      ${adjunto.tipo.startsWith("image/")
        ? html`<img class="adjunto__vista" src="${enlace}" alt="" loading="lazy">`
        : html`<span class="adjunto__vista adjunto__vista--pdf" aria-hidden="true">PDF</span>`}
      <span class="adjunto__nombre">${adjunto.nombre}</span>
    </a>
    <span class="apagado mono">${fecha(adjunto.fecha)}</span>
    ${editable ? html`<button class="boton boton--texto" type="button" data-accion="borrar-adjunto" data-id="${adjunto.id}">Borrar</button>` : ""}
  </li>`;
}

function mensajeDeshacer(anterior) {
  const detalle = {
    Abierta: "Se quitará el técnico asignado.",
    Asignada: "La avería deja de estar en curso.",
    "En curso": "La causa y la solución se conservan para corregirlas.",
  };
  return `¿Devolver la avería a «${anterior}»? ${detalle[anterior]}`;
}

function filaRepuesto() {
  const fila = document.createElement("div");
  fila.className = "repuesto";
  fila.dataset.repuesto = "";
  fila.innerHTML = convertir(html`
    <input class="entrada" name="referencia" aria-label="Referencia del repuesto" placeholder="Referencia">
    <input class="entrada" name="cantidad" type="number" min="1" value="1" aria-label="Cantidad">
    <input class="entrada" name="precio_unitario" type="number" min="0" step="0.01" inputmode="decimal" aria-label="Precio por unidad en euros" placeholder="€/ud.">
    <button class="boton boton--texto" type="button" data-accion="quitar-repuesto">Quitar</button>`);
  return fila;
}

// Un precio vacío es "sin precio" (null), no 0 €.
function precioLeido(texto) {
  return texto.trim() === "" ? null : Number(texto);
}

function leerRepuestos(formulario) {
  return [...formulario.querySelectorAll("[data-repuesto]")]
    .map((fila) => ({
      referencia: fila.querySelector("[name=referencia]").value.trim(),
      cantidad: Number(fila.querySelector("[name=cantidad]").value),
      precio_unitario: precioLeido(fila.querySelector("[name=precio_unitario]").value),
    }))
    .filter((repuesto) => repuesto.referencia);
}

function activarFichaAveria(averia) {
  const ruta = `/averias/${averia.id}`;
  const recargar = (mensaje) => {
    avisar(mensaje);
    mostrarRuta();
  };

  const formAsignar = vista.querySelector("form[data-accion=asignar]");
  if (formAsignar) {
    alEnviar(formAsignar, async (datos) => {
      await api(`${ruta}/asignar`, { metodo: "POST", datos });
      recargar("Técnico asignado.");
    });
  }

  const formResolver = vista.querySelector("form[data-accion=resolver]");
  if (formResolver) {
    alEnviar(formResolver, async (datos) => {
      await api(`${ruta}/resolver`, { metodo: "POST", datos: { ...datos, repuestos: leerRepuestos(formResolver) } });
      recargar("Avería resuelta. Queda pendiente de validar.");
    });
  }

  const formValidar = vista.querySelector("form[data-accion=validar]");
  if (formValidar) {
    // El botón pulsado decide si se cierra o se devuelve.
    let accion = "cerrar";
    formValidar.addEventListener("click", (evento) => {
      if (evento.target.type === "submit") accion = evento.target.value;
    });
    alEnviar(formValidar, async (datos) => {
      await api(`${ruta}/${accion}`, { metodo: "POST", datos });
      recargar(accion === "cerrar" ? "Avería cerrada." : "Avería devuelta al técnico.");
    });
  }

  const formHoras = vista.querySelector("form[data-accion=imputar]");
  if (formHoras) {
    alEnviar(formHoras, async (datos) => {
      await api(`${ruta}/imputaciones`, { metodo: "POST", datos });
      recargar(`${horas(datos.horas)} imputadas.`);
    });
  }

  const formAdjuntar = vista.querySelector("form[data-accion=adjuntar]");
  if (formAdjuntar) {
    alEnviar(formAdjuntar, async () => {
      if (!formAdjuntar.elements.archivo.files.length) throw new ErrorApi("Falta el archivo", 422, { archivo: "elige un archivo" });
      await api(`${ruta}/adjuntos`, { metodo: "POST", datos: new FormData(formAdjuntar) });
      recargar("Archivo adjuntado.");
    });
  }

  // La ficha y su cabecera se crean de nuevo en cada carga, así que sus escuchas no se acumulan.
  vista.querySelector(".ficha").addEventListener("click", alPulsarEnFicha);
  vista.querySelector(".cabecera").addEventListener("click", alPulsarEnFicha);

  async function alPulsarEnFicha(evento) {
    const boton = evento.target.closest("button[data-accion]");
    if (!boton) return;
    const accion = boton.dataset.accion;
    if (accion === "anadir-repuesto") {
      const fila = filaRepuesto();
      vista.querySelector("[data-repuestos]").append(fila);
      fila.querySelector("input").focus();
    } else if (accion === "quitar-repuesto") {
      boton.closest("[data-repuesto]").remove();
    } else if (["iniciar", "borrar-horas", "borrar-adjunto", "deshacer"].includes(accion)) {
      if (accion === "borrar-adjunto" && !confirm("¿Borrar este archivo?")) return;
      if (accion === "borrar-horas" && !confirm("¿Borrar esta línea de horas?")) return;
      if (accion === "deshacer" && !confirm(mensajeDeshacer(boton.dataset.anterior))) return;
      boton.disabled = true;
      try {
        if (accion === "iniciar") {
          await api(`${ruta}/iniciar`, { metodo: "POST" });
          recargar("Avería en curso.");
        } else if (accion === "deshacer") {
          await api(`${ruta}/deshacer`, { metodo: "POST" });
          recargar(`La avería ha vuelto a «${boton.dataset.anterior}».`);
        } else if (accion === "borrar-adjunto") {
          await api(`${ruta}/adjuntos/${boton.dataset.id}`, { metodo: "DELETE" });
          recargar("Archivo borrado.");
        } else {
          await api(`${ruta}/imputaciones/${boton.dataset.id}`, { metodo: "DELETE" });
          recargar("Línea de horas borrada.");
        }
      } catch (error) {
        boton.disabled = false;
        avisar(error.message, "error");
      }
    }
  }
}

// ---------- Máquinas ----------

async function pantallaMaquinas({ parametros }) {
  const filtros = { estado: parametros.get("estado"), tipo: parametros.get("tipo"), ubicacion: parametros.get("ubicacion") };
  const consulta = new URLSearchParams(Object.entries(filtros).filter(([, valor]) => valor)).toString();
  const [maquinas, todas] = await Promise.all([api(`/maquinas?${consulta}`), api("/maquinas")]);
  const ubicaciones = [...new Set(todas.map((maquina) => maquina.ubicacion).filter(Boolean))].sort();
  const hayFiltros = Object.values(filtros).some(Boolean);

  pintar(html`
    ${cabecera("Máquinas", {
      sub: `${maquinas.length} ${maquinas.length === 1 ? "máquina" : "máquinas"}${hayFiltros ? " con estos filtros" : ""}`,
      acciones: html`<a class="boton boton--principal" href="#/maquinas/nueva">Nueva máquina</a>`,
    })}
    <form class="filtros" id="filtros" aria-label="Filtrar máquinas">
      ${campo({ nombre: "estado", etiqueta: "Estado", tipo: "select", opciones: ESTADOS_MAQUINA, valor: filtros.estado, textoVacio: "Todos" })}
      ${campo({ nombre: "tipo", etiqueta: "Tipo", tipo: "select", opciones: TIPOS_MAQUINA, valor: filtros.tipo, textoVacio: "Todos" })}
      ${campo({ nombre: "ubicacion", etiqueta: "Ubicación", tipo: "select", opciones: ubicaciones, valor: filtros.ubicacion, textoVacio: "Todas" })}
      ${hayFiltros ? html`<a class="boton boton--texto" href="#/maquinas">Quitar filtros</a>` : ""}
    </form>
    ${maquinas.length
      ? html`<div class="tabla-marco"><table class="tabla">
          <thead><tr><th scope="col">Código</th><th scope="col">Nombre</th><th scope="col">Tipo</th><th scope="col">Ubicación</th><th scope="col">Criticidad</th><th scope="col">Estado</th></tr></thead>
          <tbody>${maquinas.map((maquina) => html`<tr data-enlace="#/maquinas/${maquina.id}">
            <td class="mono">${maquina.codigo}</td>
            <td><a href="#/maquinas/${maquina.id}">${maquina.nombre}</a></td>
            <td>${maquina.tipo}</td><td>${maquina.ubicacion || html`<span class="apagado">Sin indicar</span>`}</td>
            <td>${maquina.criticidad}</td><td>${marcaEstado(maquina.estado)}</td>
          </tr>`)}</tbody></table></div>`
      : hayFiltros
        ? vacio("Ninguna máquina cumple estos filtros.", "#/maquinas", "Quitar filtros")
        : vacio("Todavía no hay máquinas. Da de alta la primera para poder abrir averías sobre ella.", "#/maquinas/nueva", "Nueva máquina")}`);

  document.getElementById("filtros").addEventListener("change", (evento) => cambiarParametros(leerFormulario(evento.currentTarget)));
}

async function pantallaFichaMaquina({ id }) {
  const maquina = await api(`/maquinas/${id}/historial`);
  const fabricante = [maquina.fabricante, maquina.modelo].filter(Boolean).join(" ");

  pintar(html`
    ${cabecera(maquina.nombre, {
      sub: html`<span class="mono">${maquina.codigo}</span> &nbsp; ${marcaEstado(maquina.estado)}`,
      volver: { ruta: "#/maquinas", texto: "Volver a las máquinas" },
      acciones: html`
        ${maquina.estado !== "De baja" ? html`<a class="boton boton--principal" href="#/averias/nueva?maquina_id=${maquina.id}">Abrir avería</a>` : ""}
        <a class="boton boton--secundario" href="/api/maquinas/${maquina.id}/excel" download>Exportar a Excel</a>
        <a class="boton boton--secundario" href="#/maquinas/${maquina.id}/editar">Editar</a>
        ${maquina.estado !== "De baja" ? html`<button class="boton boton--peligro" type="button" data-accion="baja">Dar de baja</button>` : html`<button class="boton boton--principal" type="button" data-accion="reactivar">Reactivar</button>`}`,
    })}
    <dl class="datos">
      <div><dt>Tipo</dt><dd>${maquina.tipo}</dd></div>
      <div><dt>Ubicación</dt><dd>${maquina.ubicacion || "Sin indicar"}</dd></div>
      <div><dt>Criticidad</dt><dd>${maquina.criticidad}</dd></div>
      <div><dt>Fabricante y modelo</dt><dd>${fabricante || "Sin indicar"}</dd></div>
      <div><dt>Número de serie</dt><dd class="mono">${maquina.numero_serie || "—"}</dd></div>
      <div><dt>Puesta en marcha</dt><dd class="mono">${fecha(maquina.fecha_puesta_en_marcha) || "—"}</dd></div>
      <div><dt>Averías registradas</dt><dd class="mono">${maquina.averias.length}</dd></div>
      <div><dt>Horas de reparación</dt><dd class="mono">${horas(maquina.horas_totales)}</dd></div>
      <div><dt>Tiempo parada</dt><dd class="mono">${horas(maquina.tiempo_parada_total)}</dd></div>
      <div><dt>Coste de sus averías</dt><dd class="mono">${euros(maquina.coste_total)}</dd></div>
    </dl>
    <section class="seccion" aria-labelledby="historial-titulo">
      <h2 id="historial-titulo">Historial de averías</h2>
      ${maquina.averias.length
        ? tablaAverias(maquina.averias, { conMaquina: false })
        : vacio("Esta máquina no ha tenido averías.", maquina.estado !== "De baja" ? `#/averias/nueva?maquina_id=${maquina.id}` : null, "Abrir una avería")}
    </section>`);

  const botonBaja = vista.querySelector("[data-accion=baja]");
  if (botonBaja) {
    botonBaja.addEventListener("click", async () => {
      if (!confirm(`¿Dar de baja ${maquina.codigo}? Se conserva con todo su historial, pero no se podrán abrir averías sobre ella.`)) return;
      try {
        await api(`/maquinas/${maquina.id}/baja`, { metodo: "POST" });
        avisar(`${maquina.codigo} dada de baja.`);
        mostrarRuta();
      } catch (error) {
        avisar(error.message, "error");
      }
    });
  }

  const botonReactivar = vista.querySelector("[data-accion=reactivar]");
  if (botonReactivar) {
    botonReactivar.addEventListener("click", async () => {
      try {
        await api(`/maquinas/${maquina.id}/reactivar`, { metodo: "POST" });
        avisar(`${maquina.codigo} vuelve a estar operativa.`);
        mostrarRuta();
      } catch (error) {
        avisar(error.message, "error");
      }
    });
  }
}

async function pantallaFormularioMaquina({ id }) {
  const maquina = id ? await api(`/maquinas/${id}`) : {};
  const editable = !["En avería", "De baja"].includes(maquina.estado);
  const destino = id ? `#/maquinas/${id}` : "#/maquinas";

  pintar(html`
    ${cabecera(id ? `Editar ${maquina.codigo}` : "Nueva máquina", { volver: { ruta: destino, texto: "Volver" } })}
    <form class="formulario" id="formulario" novalidate>
      ${campo({ nombre: "codigo", etiqueta: "Código", obligatorio: true, valor: maquina.codigo, ayuda: "Identificador interno único, por ejemplo PRE-004.", ancho: "tercio" })}
      ${campo({ nombre: "nombre", etiqueta: "Nombre", obligatorio: true, valor: maquina.nombre, ancho: "tercio" })}
      ${campo({ nombre: "tipo", etiqueta: "Tipo", tipo: "select", obligatorio: true, opciones: TIPOS_MAQUINA, valor: maquina.tipo, textoVacio: "Elige el tipo", ancho: "tercio" })}
      ${campo({ nombre: "fabricante", etiqueta: "Fabricante", valor: maquina.fabricante, ancho: "tercio" })}
      ${campo({ nombre: "modelo", etiqueta: "Modelo", valor: maquina.modelo, ancho: "tercio" })}
      ${campo({ nombre: "numero_serie", etiqueta: "Número de serie", valor: maquina.numero_serie, ancho: "tercio" })}
      ${campo({ nombre: "ubicacion", etiqueta: "Ubicación", valor: maquina.ubicacion, ayuda: "Nave, línea o zona.", ancho: "tercio" })}
      ${campo({ nombre: "fecha_puesta_en_marcha", etiqueta: "Puesta en marcha", tipo: "date", valor: maquina.fecha_puesta_en_marcha, ancho: "tercio", extra: `max="${hoy()}"` })}
      ${campo({ nombre: "criticidad", etiqueta: "Criticidad", tipo: "select", obligatorio: true, opciones: CRITICIDADES, valor: maquina.criticidad || "Media", ancho: "tercio" })}
      ${editable
        ? campo({ nombre: "estado", etiqueta: "Estado", tipo: "select", opciones: ["Operativa", "Fuera de servicio"], valor: maquina.estado || "Operativa", ancho: "tercio" })
        : html`<div class="campo campo--tercio"><span class="campo__etiqueta">Estado</span>${marcaEstado(maquina.estado)}
            <p class="campo__ayuda">${maquina.estado === "En avería" ? "Cambiará solo al resolver sus averías." : "La máquina está dada de baja."}</p></div>`}
      <div class="formulario__pie">
        <button class="boton boton--principal" type="submit">${id ? "Guardar cambios" : "Dar de alta"}</button>
        <a class="boton boton--secundario" href="${destino}">Cancelar</a>
      </div>
    </form>`);

  alEnviar(document.getElementById("formulario"), async (datos) => {
    const guardada = await api(id ? `/maquinas/${id}` : "/maquinas", { metodo: id ? "PUT" : "POST", datos });
    avisar(id ? "Cambios guardados." : `${guardada.codigo} dada de alta.`);
    irA(`#/maquinas/${guardada.id}`);
  });
}

// ---------- Personas ----------

async function pantallaPersonas({ parametros }) {
  const filtros = { rol: parametros.get("rol"), activo: parametros.get("activo") };
  const consulta = new URLSearchParams(Object.entries(filtros).filter(([, valor]) => valor)).toString();
  const personas = await api(`/personas?${consulta}`);
  const hayFiltros = Object.values(filtros).some(Boolean);

  pintar(html`
    ${cabecera("Personas", {
      sub: "Quién detecta averías, quién las repara y quién las valida.",
      acciones: html`<a class="boton boton--principal" href="#/personas/nueva">Nueva persona</a>`,
    })}
    <form class="filtros" id="filtros" aria-label="Filtrar personas">
      ${campo({ nombre: "rol", etiqueta: "Rol", tipo: "select", opciones: ROLES, valor: filtros.rol, textoVacio: "Todos" })}
      ${campo({ nombre: "activo", etiqueta: "Situación", tipo: "select", opciones: [["true", "Activas"], ["false", "De baja"]], valor: filtros.activo, textoVacio: "Todas" })}
      ${hayFiltros ? html`<a class="boton boton--texto" href="#/personas">Quitar filtros</a>` : ""}
    </form>
    ${personas.length
      ? html`<div class="tabla-marco"><table class="tabla">
          <thead><tr><th scope="col">Nombre</th><th scope="col">Rol</th><th scope="col">Especialidad</th><th scope="col">Contacto</th><th scope="col" class="derecha">Coste por hora</th><th scope="col">Situación</th><th scope="col"><span class="visually-hidden">Acciones</span></th></tr></thead>
          <tbody>${personas.map((persona) => html`<tr>
            <td><a href="#/personas/${persona.id}/editar">${nombrePersona(persona)}</a></td>
            <td>${persona.rol}</td><td>${persona.especialidad || html`<span class="apagado">—</span>`}</td>
            <td>${persona.email || ""}${persona.email && persona.telefono ? html`<br>` : ""}${persona.telefono ? html`<span class="mono">${persona.telefono}</span>` : ""}</td>
            <td class="mono derecha">${persona.coste_hora !== null ? `${formatoNumero.format(persona.coste_hora)} €/h` : "—"}</td>
            <td>${persona.activo ? marcaEstado("Activa", "e") : marcaEstado("De baja")}</td>
            <td class="derecha">${persona.activo ? html`<button class="boton boton--texto" type="button" data-accion="baja" data-id="${persona.id}" data-nombre="${nombrePersona(persona)}">Dar de baja</button>` : html`<button class="boton boton--texto" type="button" data-accion="reactivar" data-id="${persona.id}" data-nombre="${nombrePersona(persona)}">Reactivar</button>`}</td>
          </tr>`)}</tbody></table></div>`
      : hayFiltros
        ? vacio("Nadie cumple estos filtros.", "#/personas", "Quitar filtros")
        : vacio("Todavía no hay personas. Hacen falta para abrir, reparar y cerrar averías.", "#/personas/nueva", "Nueva persona")}`);

  document.getElementById("filtros").addEventListener("change", (evento) => cambiarParametros(leerFormulario(evento.currentTarget)));
  vista.querySelectorAll("[data-accion=baja]").forEach((boton) => {
    boton.addEventListener("click", async () => {
      if (!confirm(`¿Dar de baja a ${boton.dataset.nombre}? Se conservan sus averías y horas, pero no se le podrá asignar trabajo.`)) return;
      try {
        await api(`/personas/${boton.dataset.id}/baja`, { metodo: "POST" });
        avisar(`${boton.dataset.nombre} dada de baja.`);
        mostrarRuta();
      } catch (error) {
        avisar(error.message, "error");
      }
    });
  });
  vista.querySelectorAll("[data-accion=reactivar]").forEach((boton) => {
    boton.addEventListener("click", async () => {
      try {
        await api(`/personas/${boton.dataset.id}/reactivar`, { metodo: "POST" });
        avisar(`${boton.dataset.nombre} vuelve a estar activa.`);
        mostrarRuta();
      } catch (error) {
        avisar(error.message, "error");
      }
    });
  });
}

async function pantallaFormularioPersona({ id }) {
  const persona = id ? await api(`/personas/${id}`) : {};

  pintar(html`
    ${cabecera(id ? `Editar a ${nombrePersona(persona)}` : "Nueva persona", { volver: { ruta: "#/personas", texto: "Volver a las personas" } })}
    ${id && !persona.activo ? html`<p class="campo__ayuda">Esta persona está de baja: no se le puede asignar trabajo.</p>` : ""}
    <form class="formulario" id="formulario" novalidate>
      ${campo({ nombre: "nombre", etiqueta: "Nombre", obligatorio: true, valor: persona.nombre })}
      ${campo({ nombre: "apellidos", etiqueta: "Apellidos", obligatorio: true, valor: persona.apellidos })}
      ${campo({ nombre: "rol", etiqueta: "Rol", tipo: "select", obligatorio: true, opciones: ROLES, valor: persona.rol, textoVacio: "Elige el rol", ancho: "tercio" })}
      ${campo({ nombre: "especialidad", etiqueta: "Especialidad", tipo: "select", opciones: ESPECIALIDADES, valor: persona.especialidad, textoVacio: "Ninguna", ancho: "tercio" })}
      ${campo({ nombre: "coste_hora", etiqueta: "Coste por hora (€)", tipo: "number", valor: persona.coste_hora, ancho: "tercio", extra: 'data-numero min="0" step="0.01" inputmode="decimal"' })}
      ${campo({ nombre: "email", etiqueta: "Correo", tipo: "email", valor: persona.email })}
      ${campo({ nombre: "telefono", etiqueta: "Teléfono", tipo: "tel", valor: persona.telefono })}
      <div class="formulario__pie">
        <button class="boton boton--principal" type="submit">${id ? "Guardar cambios" : "Dar de alta"}</button>
        <a class="boton boton--secundario" href="#/personas">Cancelar</a>
      </div>
    </form>`);

  alEnviar(document.getElementById("formulario"), async (datos) => {
    const guardada = await api(id ? `/personas/${id}` : "/personas", { metodo: id ? "PUT" : "POST", datos });
    avisar(id ? "Cambios guardados." : `${nombrePersona(guardada)} dada de alta.`);
    irA("#/personas");
  });
}

// ---------- Histórico ----------

async function pantallaHistorico({ parametros }) {
  const busqueda = {
    texto: parametros.get("texto") || "",
    maquina_id: parametros.get("maquina_id"),
    tipo_maquina: parametros.get("tipo_maquina"),
    tipo_fallo: parametros.get("tipo_fallo"),
  };
  const incluirPendientes = parametros.get("todas") === "1";
  const consulta = new URLSearchParams(Object.entries(busqueda).filter(([, valor]) => valor));
  consulta.set("solo_resueltas", incluirPendientes ? "false" : "true");
  const [resultados, maquinas] = await Promise.all([api(`/averias/buscar?${consulta}`), api("/maquinas")]);
  const hayBusqueda = Object.values(busqueda).some(Boolean);

  pintar(html`
    ${cabecera("Histórico de averías", { sub: "¿Ya ha pasado antes? Busca por el síntoma, la causa o la solución." })}
    <form class="filtros" id="busqueda" role="search">
      ${campo({ nombre: "texto", etiqueta: "Buscar", tipo: "search", valor: busqueda.texto, ancho: "ancho", ayuda: "Por ejemplo: retén, no sube, fusible. No importan las tildes." })}
      ${campo({ nombre: "maquina_id", etiqueta: "Máquina", tipo: "select", opciones: maquinas.map((maquina) => [maquina.id, `${maquina.codigo}, ${maquina.nombre}`]), valor: busqueda.maquina_id, textoVacio: "Todas" })}
      ${campo({ nombre: "tipo_maquina", etiqueta: "Tipo de máquina", tipo: "select", opciones: TIPOS_MAQUINA, valor: busqueda.tipo_maquina, textoVacio: "Todos" })}
      ${campo({ nombre: "tipo_fallo", etiqueta: "Tipo de fallo", tipo: "select", opciones: TIPOS_FALLO, valor: busqueda.tipo_fallo, textoVacio: "Todos" })}
      ${casilla("todas", "Incluir las no resueltas", incluirPendientes)}
      <button class="boton boton--principal" type="submit">Buscar</button>
    </form>
    <p class="apagado" aria-live="polite">${resultados.length} ${resultados.length === 1 ? "resultado" : "resultados"}</p>
    ${resultados.length
      ? html`<ol class="registro">${resultados.map(resultadoHistorico)}</ol>`
      : vacio(hayBusqueda ? "Nada parecido en el histórico. Prueba con otra palabra o quita algún filtro." : "Aún no hay averías resueltas que consultar.", hayBusqueda ? "#/historico" : null, "Limpiar la búsqueda")}`);

  const formulario = document.getElementById("busqueda");
  formulario.addEventListener("submit", (evento) => {
    evento.preventDefault();
    const datos = leerFormulario(formulario);
    cambiarParametros({ ...datos, todas: datos.todas ? "1" : null });
  });
}

function resultadoHistorico(averia) {
  return html`<li>
    <div class="registro__meta">
      <span class="mono">${averia.numero}</span>
      <span class="mono">${averia.maquina_codigo}</span>
      <span>${averia.maquina_nombre}</span>
      <span class="mono">${fecha(averia.fecha_deteccion)}</span>
      <span>${marcaEstado(averia.estado)}</span>
    </div>
    <div>
      <h3><a href="#/averias/${averia.id}">${averia.titulo}</a></h3>
      <dl>
        <dt>Síntoma</dt><dd>${averia.sintoma}</dd>
        ${averia.causa_raiz ? html`<dt>Causa</dt><dd>${averia.causa_raiz}</dd>` : ""}
        ${averia.solucion ? html`<dt>Solución</dt><dd>${averia.solucion}</dd>` : ""}
        ${averia.recomendacion_preventiva ? html`<dt>Prevención</dt><dd>${averia.recomendacion_preventiva}</dd>` : ""}
      </dl>
    </div>
  </li>`;
}

// ---------- Indicadores ----------

async function pantallaIndicadores() {
  const [indicadores, porMaquina, porTecnico] = await Promise.all([
    api("/indicadores"),
    api("/horas/por-maquina"),
    api("/horas/por-tecnico"),
  ]);
  const total = porTecnico.reduce((suma, fila) => suma + fila.horas, 0);
  // Une en una sola fila las horas y los tiempos medios de cada máquina.
  const maquinas = porMaquina.map((fila) => ({ ...fila, ...indicadores.por_maquina.find((otra) => otra.id === fila.id) }));

  pintar(html`
    ${cabecera("Indicadores", { sub: "Cuánto se tarda en reparar, cada cuánto se falla y cuánto cuesta." })}
    <section aria-labelledby="tiempos">
      <h2 id="tiempos" class="visually-hidden">Tiempos medios</h2>
      <div class="planta">
        ${datoIndicador(conUnidad(indicadores.mttr_horas, "h"), "MTTR: tiempo medio de reparación, desde que se detecta la avería hasta que se resuelve")}
        ${datoIndicador(conUnidad(indicadores.mtbf_dias, "días"), "MTBF: tiempo medio entre una avería y la siguiente de la misma máquina")}
        ${datoIndicador(horas(total), "de trabajo imputadas por los técnicos")}
      </div>
    </section>
    <section class="seccion" aria-labelledby="por-prioridad">
      <h2 id="por-prioridad">Averías pendientes por prioridad</h2>
      <div class="planta">
        ${Object.entries(indicadores.pendientes_por_prioridad).map(([prioridad, cantidad]) =>
          datoPlanta(cantidad, prioridad, `#/averias?prioridad=${prioridad}&pendientes=1`, prioridad === "Urgente" && cantidad > 0))}
      </div>
    </section>
    <section class="seccion" aria-labelledby="por-maquina">
      <h2 id="por-maquina">Por máquina</h2>
      ${tablaTotales(maquinas, [
        ["Código", (fila) => html`<span class="mono">${fila.codigo}</span>`],
        ["Máquina", (fila) => html`<a href="#/maquinas/${fila.id}">${fila.nombre}</a>`],
        ["MTTR", (fila) => html`<span class="mono">${conUnidad(fila.mttr_horas, "h")}</span>`],
        ["MTBF", (fila) => html`<span class="mono">${conUnidad(fila.mtbf_dias, "días")}</span>`],
      ], "#/maquinas")}
      <p class="nota apagado">El coste incluye la mano de obra y los repuestos. Un guion significa que todavía no hay datos para calcular la media.</p>
    </section>
    <section class="seccion" aria-labelledby="por-tecnico">
      <h2 id="por-tecnico">Por técnico</h2>
      ${tablaTotales(porTecnico, [["Técnico", (fila) => fila.tecnico]], "#/personas")}
      <p class="nota apagado">El coste incluye solo sus horas.</p>
    </section>`);
}

// Una media sin datos llega vacía: se pinta un guion, porque un 0 parecería un dato real.
function conUnidad(valor, unidad) {
  return valor === null ? "–" : `${formatoNumero.format(valor)} ${unidad}`;
}

function datoIndicador(cifra, etiqueta) {
  return html`<div class="planta__dato">
    <span class="planta__cifra">${cifra}</span>
    <span class="planta__etiqueta">${etiqueta}</span>
  </div>`;
}

function tablaTotales(filas, columnas, enlaceVacio) {
  if (!filas.length) return vacio("Todavía no hay datos.", enlaceVacio, "Ir a darlos de alta");
  return html`<div class="tabla-marco"><table class="tabla">
    <thead><tr>${columnas.map(([titulo]) => html`<th scope="col">${titulo}</th>`)}<th scope="col" class="derecha">Averías</th><th scope="col" class="derecha">Horas</th><th scope="col" class="derecha">Coste</th></tr></thead>
    <tbody>${filas.map((fila) => html`<tr>${columnas.map(([, valor]) => html`<td>${valor(fila)}</td>`)}<td class="mono derecha">${fila.averias}</td><td class="mono derecha">${horas(fila.horas)}</td><td class="mono derecha">${euros(fila.coste)}</td></tr>`)}</tbody>
  </table></div>`;
}

// ---------- Arranque ----------

// Las filas de tabla con data-enlace se abren al pulsarlas en cualquier punto.
vista.addEventListener("click", (evento) => {
  const fila = evento.target.closest("tr[data-enlace]");
  if (fila && !evento.target.closest("a, button")) irA(fila.dataset.enlace);
  if (evento.target.closest("[data-accion=reintentar]")) mostrarRuta();
});

window.addEventListener("hashchange", mostrarRuta);
document.querySelector(".menu__movil .menu__lista").innerHTML = document.querySelector(".menu__lista--ancha").innerHTML;
mostrarRuta();
