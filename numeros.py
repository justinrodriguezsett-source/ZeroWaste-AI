import re
import unicodedata


# Convertir cantidades escritas en español a números

def convertir_numeros(texto):

    texto = texto.lower()

    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        letra for letra in texto
        if unicodedata.category(letra) != "Mn"
    )
    # Reconocer centenas femeninas
    femeninos = {
        "doscientas": "doscientos",
        "trescientas": "trescientos",
        "cuatrocientas": "cuatrocientos",
        "quinientas": "quinientos",
        "seiscientas": "seiscientos",
        "setecientas": "setecientos",
        "ochocientas": "ochocientos",
        "novecientas": "novecientos"
    }

    for femenino, masculino in femeninos.items():
        texto = re.sub(
            rf"\b{femenino}\b",
            masculino,
            texto
        )
        
    unidades = [
        "cero", "uno", "dos", "tres", "cuatro",
        "cinco", "seis", "siete", "ocho", "nueve",
        "diez", "once", "doce", "trece", "catorce",
        "quince", "dieciseis", "diecisiete",
        "dieciocho", "diecinueve"
    ]

    decenas = {
        20: "veinte",
        30: "treinta",
        40: "cuarenta",
        50: "cincuenta",
        60: "sesenta",
        70: "setenta",
        80: "ochenta",
        90: "noventa"
    }

    centenas = {
        100: "ciento",
        200: "doscientos",
        300: "trescientos",
        400: "cuatrocientos",
        500: "quinientos",
        600: "seiscientos",
        700: "setecientos",
        800: "ochocientos",
        900: "novecientos"
    }

    numeros = {
        palabra: numero
        for numero, palabra in enumerate(unidades)
    }

    # Construir números del 20 al 99
    for valor, palabra in decenas.items():

        numeros[palabra] = valor

        for i in range(1, 10):

            if valor == 20:
                nombre = "veinti" + unidades[i]
            else:
                nombre = palabra + " y " + unidades[i]

            numeros[nombre] = valor + i

    # Construir números del 100 al 999
    menores = numeros.copy()

    numeros["cien"] = 100

    for valor, palabra in centenas.items():

        if valor != 100:
            numeros[palabra] = valor

        for nombre, cantidad in menores.items():

            if cantidad > 0:
                numeros[palabra + " " + nombre] = (
                    valor + cantidad
                )

        # Reconocer variantes de números
    numeros["veintiun"] = 21
    numeros["veintiuna"] = 21

    # Reconocer primero las expresiones más largas
    palabras = sorted(numeros, key=len, reverse=True)

    patron = r"\b(?:" + "|".join(
        re.escape(p) for p in palabras
    ) + r")\b"

    texto = re.sub(
        patron,
        lambda m: str(numeros[m.group(0)]),
        texto
    )

    # Reconocer un millón y un mil
    texto = re.sub(
        r"\bun(?=\s+(?:millon|mil)\b)",
        "1",
        texto
    )

    # Interpretar millones, miles y unidades
    patron_grande = (
        r"(?<![\w.,])"
        r"(?:(\d{1,3})\s+millones?\b|"
        r"(\d{1,3})\s+millon\b)"
        r"(?:\s+(?:(\d{1,3})\s+)?mil\b)?"
        r"(?:\s+(\d{1,3})\b)?"
    )

    def calcular_millones(coincidencia):

        millones = int(
            coincidencia.group(1)
            or coincidencia.group(2)
        )

        miles = int(coincidencia.group(3) or 0)
        resto = int(coincidencia.group(4) or 0)

        if " mil " in coincidencia.group(0) + " ":
            if coincidencia.group(3) is None:
                miles = 1

        return str(
            millones * 1000000 + miles * 1000 + resto
        )

    texto = re.sub(
        patron_grande,
        calcular_millones,
        texto
    )

    # Interpretar cantidades en miles
    patron_miles = (
        r"(?<![\w.,])"
        r"(?:(\d{1,3})\s+)?mil\b"
        r"(?:\s+(\d{1,3})\b)?"
    )

    def calcular_miles(coincidencia):

        miles = int(coincidencia.group(1) or 1)
        resto = int(coincidencia.group(2) or 0)

        return str(miles * 1000 + resto)

    texto = re.sub(
        patron_miles,
        calcular_miles,
        texto
    )

    return texto


# Pruebas de funcionamiento

if __name__ == "__main__":

    pruebas = [
        "Produzco trescientos croissants",
        "Produzco doscientos cincuenta",
        "Tengo cincuenta unidades",
        "Quiero producir ciento veinte",
        "Aumentar un veinte por ciento",
        "Produzco mil quinientos",
        "Produzco dos mil trescientos cincuenta",
        "Produzco veinticinco mil",
        "Tengo ciento cincuenta mil unidades",
        "Produzco un millón",
        "Produzco dos millones quinientos mil",
        "Produzco tres millones dos mil quinientos"
    ]

    for pregunta in pruebas:
        print(convertir_numeros(pregunta))