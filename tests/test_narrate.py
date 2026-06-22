"""Testes para o módulo de narrativa (geração de texto via LLM)."""
from unittest.mock import patch, MagicMock

from src.narrate import gerar_explicacao_paciente, _carregar_prompt


DADOS_EXEMPLO = {
    "tecnica_provavel": "VMAT (Arcoterapia Volumétrica)",
    "numero_fracoes": 25,
    "numero_campos": 2,
    "dose_total_gy": 50.0,
    "dose_por_fracao_gy": 2.0,
    "maquina": "TrueBeam",
    "alvos_tecnicos": ["PTV_50"],
    "orgaos_protegidos": ["Coracao", "Pulmao_E"],
}


def test_carregar_prompt_injeta_dados():
    """O prompt carregado deve conter os dados técnicos e os placeholders preenchidos."""
    prompt = _carregar_prompt(DADOS_EXEMPLO)

    assert "25" in prompt          # numero_fracoes
    assert "PTV_50" in prompt      # dados_tecnicos (JSON embutido)
    assert "PROIBIDO" in prompt    # guardrails do template original


def test_gerar_explicacao_sem_api_key(monkeypatch):
    """Sem GEMINI_API_KEY no ambiente, deve retornar mensagem de erro amigável (sem crashar)."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    resultado = gerar_explicacao_paciente(DADOS_EXEMPLO)

    assert resultado.startswith("⚠️")
    assert "GEMINI_API_KEY" in resultado


def test_gerar_explicacao_chama_llm_e_retorna_texto(monkeypatch):
    """Com a API mockada, deve retornar exatamente o texto gerado pelo modelo."""
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key-for-test")

    fake_response = MagicMock()
    fake_response.text = "Você vai fazer um tratamento na região do peito, em 25 sessões."

    with patch("src.narrate.genai.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = fake_response
        mock_client_cls.return_value = mock_client

        resultado = gerar_explicacao_paciente(DADOS_EXEMPLO)

    assert resultado == fake_response.text
    mock_client.models.generate_content.assert_called_once()


def test_gerar_explicacao_trata_erro_da_api(monkeypatch):
    """Se a chamada à API falhar, deve retornar mensagem de erro amigável (sem crashar)."""
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key-for-test")

    with patch("src.narrate.genai.Client") as mock_client_cls:
        mock_client_cls.side_effect = Exception("timeout simulado")

        resultado = gerar_explicacao_paciente(DADOS_EXEMPLO)

    assert resultado.startswith("⚠️")
