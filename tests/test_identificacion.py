from app.utils.identificacion_validator import es_cedula_valida, es_ruc_valido


def test_cedula_ecuatoriana_valida():
    assert es_cedula_valida("1710034065") is True
    assert es_cedula_valida("0926687856") is True


def test_cedula_ecuatoriana_invalida():
    assert es_cedula_valida("1710034064") is False  # dígito verificador incorrecto
    assert es_cedula_valida("9910034065") is False  # provincia inválida
    assert es_cedula_valida("12345") is False       # longitud inválida
    assert es_cedula_valida("abcdefghij") is False  # no numérica
    assert es_cedula_valida(None) is False


def test_ruc_ecuatoriano():
    assert es_ruc_valido("1790016919001") is True   # sociedad privada
    assert es_ruc_valido("1710034065001") is True   # persona natural
    assert es_ruc_valido("1710034065000") is False  # establecimiento 000 inválido
    assert es_ruc_valido("179001691999") is False   # 12 dígitos
