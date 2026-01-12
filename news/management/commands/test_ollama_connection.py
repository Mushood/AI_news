"""
Django management command to test Ollama connection and list available models.
"""

import os
from django.core.management.base import BaseCommand
import ollama


class Command(BaseCommand):
    help = 'Test connection to Ollama and list available models'

    def add_arguments(self, parser):
        parser.add_argument(
            '--host',
            type=str,
            default='http://172.28.112.1:11434',
            help='Ollama host URL (default: http://172.28.112.1:11434)',
        )
        parser.add_argument(
            '--skip-test',
            action='store_true',
            help='Skip the test generation step',
        )
        parser.add_argument(
            '--debug',
            action='store_true',
            help='Show debug information about model structure',
        )

    def handle(self, *args, **options):
        ollama_host = options.get('host', 'http://172.28.112.1:11434')
        skip_test = options.get('skip_test', False)
        debug = options.get('debug', False)
        
        # Configure Ollama to connect to specified host
        os.environ['OLLAMA_HOST'] = ollama_host
        
        self.stdout.write(self.style.SUCCESS('🔌 Testing Ollama Connection'))
        self.stdout.write('=' * 40)
        
        try:
            # Test basic connection
            self.stdout.write(f'🌐 Connecting to Ollama at {ollama_host}...')
            
            # List available models
            models = ollama.list()
            available_models = models['models']
            
            if debug and available_models:
                self.stdout.write('🔍 Debug: Model structure:')
                self.stdout.write(f'   Type: {type(available_models[0])}')
                if isinstance(available_models[0], dict):
                    self.stdout.write(f'   Keys: {list(available_models[0].keys())}')
                    self.stdout.write(f'   Full dict: {available_models[0]}')
                else:
                    self.stdout.write(f'   Attributes: {[a for a in dir(available_models[0]) if not a.startswith("_")]}')
                    self.stdout.write(f'   __dict__: {getattr(available_models[0], "__dict__", "N/A")}')
                self.stdout.write('')
            
            self.stdout.write(self.style.SUCCESS('✅ Successfully connected to Ollama!'))
            self.stdout.write(f'📊 Found {len(available_models)} available models:')
            self.stdout.write('-' * 40)
            
            if not available_models:
                self.stdout.write(self.style.WARNING('⚠️ No models found. Please pull a model first:'))
                self.stdout.write('   ollama pull llama3.2')
                self.stdout.write('   ollama pull llama3.1')
                self.stdout.write('   ollama pull mistral')
                return
            
            for i, model in enumerate(available_models, 1):
                # Convert model to dict if it's an object
                if not isinstance(model, dict):
                    try:
                        # Try to convert to dict if it has dict() method or can be converted
                        if hasattr(model, 'dict'):
                            model = model.dict()
                        elif hasattr(model, '__dict__'):
                            model = model.__dict__
                        else:
                            # Try to access as dict-like object
                            model = dict(model) if hasattr(model, 'keys') else model
                    except:
                        pass
                
                # Now handle as dict
                if isinstance(model, dict):
                    model_name = model.get('name', model.get('model', 'Unknown'))
                    model_size = model.get('size', 'Unknown')
                    model_modified = model.get('modified', model.get('modified_at', 'Unknown'))
                else:
                    # Fallback: try to get attributes
                    model_name = getattr(model, 'name', getattr(model, 'model', str(model)))
                    model_size = getattr(model, 'size', 'Unknown')
                    model_modified = getattr(model, 'modified', getattr(model, 'modified_at', 'Unknown'))

                self.stdout.write(f'{i}. {model_name}')
                self.stdout.write(f'   Size: {model_size}')
                self.stdout.write(f'   Modified: {model_modified}')
                self.stdout.write('')
            
            # Test a simple generation
            if not skip_test:
                self.stdout.write('🧪 Testing model generation...')
                # Get the first model name, handling both dict and object types
                first_model = available_models[0]
                
                # Convert to dict if needed (same logic as above)
                if not isinstance(first_model, dict):
                    try:
                        if hasattr(first_model, 'dict'):
                            first_model = first_model.dict()
                        elif hasattr(first_model, '__dict__'):
                            first_model = first_model.__dict__
                        else:
                            first_model = dict(first_model) if hasattr(first_model, 'keys') else first_model
                    except:
                        pass
                
                # Extract model name
                if isinstance(first_model, dict):
                    test_model = first_model.get('name') or first_model.get('model')
                else:
                    test_model = getattr(first_model, 'name', getattr(first_model, 'model', None))
                
                if not test_model or test_model == 'Unknown':
                    self.stdout.write(self.style.WARNING('⚠️ Cannot test generation: model name not available'))
                    self.stdout.write('   Available keys/attributes:')
                    if isinstance(first_model, dict):
                        self.stdout.write(f'   {list(first_model.keys())}')
                    else:
                        self.stdout.write(f'   Type: {type(first_model)}')
                        self.stdout.write(f'   Attributes: {[a for a in dir(first_model) if not a.startswith("_")]}')
                    return
                
                self.stdout.write(f'Using model: {test_model}')
                
                response = ollama.generate(
                    model=test_model,
                    prompt="Hello, can you respond with just 'Hi there!'?",
                    options={'num_predict': 10}
                )
                
                self.stdout.write(self.style.SUCCESS('✅ Test generation successful!'))
                self.stdout.write(f"Response: {response['response']}")
            
            self.stdout.write('')
            self.stdout.write(self.style.SUCCESS('🎉 Ollama connection test completed successfully!'))
            self.stdout.write('You can now use the RAG system with your available models.')
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Error connecting to Ollama: {str(e)}'))
            self.stdout.write('')
            self.stdout.write('Troubleshooting tips:')
            self.stdout.write('1. Make sure Ollama is running: ollama serve')
            self.stdout.write(f'2. Check if Ollama is accessible at {ollama_host}')
            self.stdout.write('3. Try pulling a model: ollama pull llama3.2')
            import traceback
            self.stdout.write(traceback.format_exc())
