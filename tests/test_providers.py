"""
Tests para los providers de IA (mocked HTTP calls)
"""
import os
import sys
import pytest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))


class TestOllamaProvider:
    @patch("providers.ollama.requests.post")
    def test_call_ollama_success(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"message": {"content": '{"name": "Test"}'}}
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        from providers.ollama import call_ollama
        result = call_ollama("sys", "user")
        assert len(result) > 0

    @patch("providers.ollama.requests.post")
    def test_call_ollama_connection_error(self, mock_post):
        import requests
        mock_post.side_effect = requests.exceptions.ConnectionError("Connection refused")

        from providers.ollama import call_ollama
        with pytest.raises(RuntimeError, match="No se pudo conectar a Ollama"):
            call_ollama("sys", "user")

    @patch("providers.ollama.requests.get")
    def test_list_ollama_models_empty(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"models": []}
        mock_get.return_value = mock_resp

        from providers.ollama import list_ollama_models
        models = list_ollama_models()
        assert models == []

    @patch("providers.ollama.requests.get")
    def test_list_ollama_models_with_data(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"models": [{"name": "llama3.2"}, {"name": "mistral"}]}
        mock_get.return_value = mock_resp

        from providers.ollama import list_ollama_models
        models = list_ollama_models()
        assert "llama3.2" in models

    @patch("providers.ollama.requests.get")
    def test_list_ollama_models_connection_error(self, mock_get):
        import requests
        mock_get.side_effect = requests.exceptions.ConnectionError()

        from providers.ollama import list_ollama_models
        models = list_ollama_models()
        assert models == []


class TestDeepSeekProvider:
    @patch("providers.deepseek.DEEPSEEK_API_KEY", "sk-test-key")
    @patch("providers.deepseek.requests.post")
    def test_call_deepseek_success(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"choices": [{"message": {"content": "result"}}]}
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        from providers.deepseek import call_deepseek
        result = call_deepseek("sys", "user")
        assert result == "result"

    @patch("providers.deepseek.DEEPSEEK_API_KEY", "")
    def test_call_deepseek_no_api_key(self):
        from providers.deepseek import call_deepseek
        with pytest.raises(RuntimeError, match="DEEPSEEK_API_KEY"):
            call_deepseek("sys", "user")

    @patch("providers.deepseek.DEEPSEEK_API_KEY", "sk-test-key")
    @patch("providers.deepseek.requests.post")
    def test_call_deepseek_http_error(self, mock_post):
        import requests
        mock_resp = MagicMock()
        mock_resp.status_code = 401
        mock_resp.text = "Unauthorized"
        mock_resp.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_resp)
        mock_post.return_value = mock_resp

        from providers.deepseek import call_deepseek
        with pytest.raises(RuntimeError, match="Error de DeepSeek"):
            call_deepseek("sys", "user")


class TestOpenRouterProvider:
    @patch("providers.openrouter.OPENROUTER_API_KEY", "sk-or-test")
    @patch("providers.openrouter.requests.post")
    def test_call_openrouter_success(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"choices": [{"message": {"content": "result"}}]}
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        from providers.openrouter import call_openrouter
        result = call_openrouter("sys", "user")
        assert result == "result"

    @patch("providers.openrouter.OPENROUTER_API_KEY", "")
    def test_call_openrouter_no_api_key(self):
        from providers.openrouter import call_openrouter
        with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
            call_openrouter("sys", "user")


class TestNvidiaProvider:
    @patch("providers.nvidia.NVIDIA_API_KEY", "nvapi-test")
    @patch("providers.nvidia.requests.post")
    def test_call_nvidia_success(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"choices": [{"message": {"content": "result"}}]}
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        from providers.nvidia import call_nvidia
        result = call_nvidia("sys", "user")
        assert result == "result"

    @patch("providers.nvidia.NVIDIA_API_KEY", "")
    def test_call_nvidia_no_api_key(self):
        from providers.nvidia import call_nvidia
        with pytest.raises(RuntimeError, match="NVIDIA_API_KEY"):
            call_nvidia("sys", "user")
