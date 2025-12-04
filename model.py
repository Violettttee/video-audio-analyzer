import os
import json
import time
import requests

class Model:
    def __init__(self, model_name):
        self.model_name = model_name
        self.temperature = 1.0
        self.max_tokens = 4096

class VolcengineModel(Model):
    def __init__(self, model_name="doubao-seed-1-6-thinking-250715"):
        super().__init__(model_name)
        self.available_models = ["doubao-seed-1-6-thinking-250715"]

class GeminiModel(Model):
    def __init__(self, model_name="gemini-3-pro-preview"):
        super().__init__(model_name)
        self.available_models = ["gemini-2.5-pro", "gemini-3-pro-preview"]