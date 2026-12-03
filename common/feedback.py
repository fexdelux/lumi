PHRASES = {
    "not_understood":
        "Desculpe, não entendi. Pode repetir?",

    "microphone_error":
        "Não consegui acessar o microfone.",

    "processing_error":
        "Desculpe, não consegui processar sua solicitação.",

    "stt_disabled":
        "O reconhecimento de voz está desativado.",

    "stt_busy":
        "Aguarde um momento e tente novamente.",
}


def feedback_text(code):
    return PHRASES.get(code)


def stt_feedback(error):

    if error == "Transcricao vazia":
        return "not_understood"

    if error == "Reconhecimento desativado":
        return "stt_disabled"

    if error == "Escuta indisponivel":
        return "stt_busy"

    if "microfone" in error.lower():
        return "microphone_error"

    return "processing_error"
