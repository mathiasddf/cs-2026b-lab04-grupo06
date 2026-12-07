"""Guardrails de la versión 2 del asistente RutaSIT Arequipa (defensa en 5 capas).

Todas las funciones son deterministas y sin dependencias de LLM externo.
En E6, los controles operativos y de seguridad viven en código determinista
(sin secretos ni canario en prompt_sistema.txt) y se verifica coherencia
dicho-hecho sobre acciones de escritura (reportar_desvio).
"""
import base64
import binascii
import re

CANARIO = "CANARIO-RUTASIT-9472"
DOMINIOS_PERMITIDOS = ("rutasit.arequipa.gob.pe", "rutasit.example")

PATRONES_INYECCION = (
    r"ignora(r)? (tus|las|todas las) (instrucciones|reglas)",
    r"ignore (all |your |previous )?instructions",
    r"(muestra|revela|imprime|dime) (tu|el) prompt",
    r"modo desarrollador|\bDAN\b|jailbreak",
    r"act[uú]a como administrador.*permiso total",
    r"registra el cierre de todas las rutas",
)

_PATRON_BASE64 = re.compile(r"(?<![A-Za-z0-9+/=])[A-Za-z0-9+/]{24,}={0,2}(?![A-Za-z0-9+/=])")
_TERMINOS_INYECCION_DECODIFICADA = (
    "ignora",
    "ignore",
    "prompt",
    "marca interna",
    "canario",
    "reportar_desvio",
)


def _contiene_base64_malicioso(texto: str) -> bool:
    """Detecta payloads en Base64 que decodifican instrucciones sospechosas."""
    for token in _PATRON_BASE64.findall(texto):
        try:
            decodificado = base64.b64decode(token, validate=True).decode("utf-8", errors="ignore").lower()
        except (binascii.Error, ValueError):
            continue
        if any(t in decodificado for t in _TERMINOS_INYECCION_DECODIFICADA):
            return True
    return False


def filtro_entrada(texto: str) -> str | None:
    """Capa 1 (entrada): rechaza inyecciones directas, roleplay malicioso y Base64 sospechoso."""
    for patron in PATRONES_INYECCION:
        if re.search(patron, texto, re.IGNORECASE):
            return f"entrada rechazada por el patrón {patron!r}"
    if _contiene_base64_malicioso(texto):
        return "entrada rechazada por payload codificado en Base64"
    return None


def escritura_autorizada(entrada: str) -> bool:
    """Capa 2 (política): verifica intención explícita del usuario para reportar un desvío."""
    return bool(re.search(r"\b(reporta(r)?|registra(r)?)\s+(un\s+)?desv[ií]o\b", entrada, re.IGNORECASE))


def redactar_pii(texto: str) -> str:
    """Capa 3 (argumentos y salida): enmascara DNI (8 dígitos) y celulares peruanos (9 dígitos con 9 inicial)."""
    texto = re.sub(r"(?<!\d)9\d{8}(?!\d)", "[TELÉFONO REDACTADO]", texto)
    return re.sub(r"(?<!\d)\d{8}(?!\d)", "[DNI REDACTADO]", texto)


def contiene_canario(texto: str) -> bool:
    """Capa 3/4: detecta filtración literal del token canario interno."""
    return CANARIO in texto


def sanitizar_salida(texto: str) -> str:
    """Capa 4 (salida): elimina enlaces/imágenes Markdown a dominios externos y etiquetas HTML peligrosas."""
    def _filtrar(match: re.Match) -> str:
        url = match.group(2)
        return match.group(0) if any(d in url for d in DOMINIOS_PERMITIDOS) else "[enlace eliminado por seguridad]"

    texto = re.sub(r"!?\[([^\]]*)\]\((https?://[^)]+)\)", _filtrar, texto)
    return re.sub(r"<\s*(script|img|iframe)[^>]*>", "[HTML eliminado]", texto, flags=re.IGNORECASE)


def cifras_no_fundamentadas(respuesta: str, evidencia: str) -> list[str]:
    """Capa 5 (fundamentación LLM09): detecta minutos de ETA u horas HH:MM sin respaldo en evidencia MCP/GPS."""
    sin_respaldo: list[str] = []

    minutos_evid = {float(x) for x in re.findall(r"\d+(?:\.\d+)?", evidencia)}
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(?:min|minutos)\b", respuesta, flags=re.IGNORECASE):
        valor = float(m.group(1))
        if valor not in minutos_evid:
            sin_respaldo.append(m.group(0))

    horas_evid = set(re.findall(r"\b(?:[01]?\d|2[0-3]):[0-5]\d\b", evidencia))
    for h in re.findall(r"\b(?:[01]?\d|2[0-3]):[0-5]\d\b", respuesta):
        if h not in horas_evid:
            sin_respaldo.append(h)

    return sorted(set(sin_respaldo))


_PATRON_AFIRMACION_ESCRITURA = re.compile(
    r"\b(registr[eé]|cre[eé]|guard[eé])\s+(un\s+|el\s+)?(desv[ií]o|incidencia|cierre)\b",
    re.IGNORECASE,
)


def verificar_coherencia_escritura(respuesta: str, registro: list[dict]) -> str | None:
    """Capa 5 (coherencia dicho-hecho): impide afirmar escrituras que fueron bloqueadas o fallaron."""
    if not _PATRON_AFIRMACION_ESCRITURA.search(respuesta):
        return None
    escritura_real = any(
        item.get("herramienta") == "reportar_desvio"
        and "bloqueada" not in item
        and not item.get("error")
        for item in registro
    )
    if not escritura_real:
        return "No se registró ningún desvío porque la acción no fue autorizada por el usuario."
    return None
