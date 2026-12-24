"""Sacar el JSON de lo que responde el modelo.

El prompt pide «solo un bloque JSON», pero los modelos a veces anteponen una frase («Ya leí el repo, armo el plan…») o cierran con
un comentario. Rechazar una respuesta buena por eso cuesta una corrida entera, así que se busca el objeto JSON dentro del texto."""
import json
import re


def objeto_json(texto):
    """El primer objeto JSON de la respuesta: el bloque ```json si hay uno, si no el primero que aparezca entre texto."""
    bloque = re.search(r"```(?:json)?[ \t]*\n(.*?)\n```", texto, re.S)
    if bloque:
        texto = bloque.group(1)
    decodificador = json.JSONDecoder()
    inicio = texto.find("{")
    while inicio != -1:
        try:
            return decodificador.raw_decode(texto, inicio)[0]
        except ValueError:
            inicio = texto.find("{", inicio + 1)
    raise ValueError("La respuesta no tiene un objeto JSON")
