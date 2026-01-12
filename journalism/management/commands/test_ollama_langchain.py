"""
Django management command to test Ollama connection with LangChain.
"""

import os
from django.core.management.base import BaseCommand
from langchain_ollama import ChatOllama
# LangChain imports
from langchain_core.prompts import PromptTemplate

class Command(BaseCommand):
    help = 'Test Ollama connection with LangChain'

    def add_arguments(self, parser):
        parser.add_argument(
            '--model',
            type=str,
            default='llama3.2',
            help='Ollama model to use (default: llama3.2)',
        )

    def handle(self, *args, **options):
        model_name = options.get('model', 'llama3.2')
        llm = ChatOllama(
            model=model_name,
            temperature=0,
        )

        messages = [
            (
                "system",
                "You are a helpful assistant that translates English to French. Translate the user sentence.",
            ),
            ("human", "I love programming."),
        ]
        ai_msg = llm.invoke(messages)
        print(ai_msg.content)

