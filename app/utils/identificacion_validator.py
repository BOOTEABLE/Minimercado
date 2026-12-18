"""Validador de cédula ecuatoriana (10 dígitos) y RUC ecuatoriano (13 dígitos)."""


def es_cedula_valida(cedula: str | None) -> bool:
    """Valida una cédula ecuatoriana de 10 dígitos mediante el algoritmo oficial Módulo 10."""
    if not cedula or not cedula.isdigit() or len(cedula) != 10:
        return False

    provincia = int(cedula[:2])
    if not ((1 <= provincia <= 24) or provincia == 30):
        return False

    tercer_digito = int(cedula[2])
    if not (0 <= tercer_digito <= 5):
        return False

    coeficientes = [2, 1, 2, 1, 2, 1, 2, 1, 2]
    suma = 0
    for i in range(9):
        valor = int(cedula[i]) * coeficientes[i]
        if valor >= 10:
            valor -= 9
        suma += valor

    residuo = suma % 10
    esperado = 0 if residuo == 0 else 10 - residuo
    return int(cedula[9]) == esperado


def _validar_modulo_11(ruc: str, coeficientes: list[int], pos_verificador: int) -> bool:
    suma = sum(int(ruc[i]) * coef for i, coef in enumerate(coeficientes))
    residuo = suma % 11
    esperado = 0 if residuo == 0 else 11 - residuo
    if esperado == 10:
        return False
    return int(ruc[pos_verificador]) == esperado


def es_ruc_valido(ruc: str | None) -> bool:
    """Valida un RUC ecuatoriano de 13 dígitos (persona natural, entidad pública o sociedad privada)."""
    if not ruc or not ruc.isdigit() or len(ruc) != 13:
        return False

    provincia = int(ruc[:2])
    if not ((1 <= provincia <= 24) or provincia == 30):
        return False

    tercer_digito = int(ruc[2])

    # Persona natural
    if 0 <= tercer_digito <= 5:
        return not ruc.endswith("000") and es_cedula_valida(ruc[:10])

    # Entidad pública
    if tercer_digito == 6:
        if ruc.endswith("0000"):
            return False
        return _validar_modulo_11(ruc, [3, 2, 7, 6, 5, 4, 3, 2], 8)

    # Sociedad privada / extranjera
    if tercer_digito == 9:
        if ruc.endswith("000"):
            return False
        return _validar_modulo_11(ruc, [4, 3, 2, 7, 6, 5, 4, 3, 2], 9)

    return False
