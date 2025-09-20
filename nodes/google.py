import os
import json
import base64
import google.genai as genai
from google.genai import types
from typing import Dict, Any, Optional, Callable, Type, Tuple

# Import utils from the parent directory
import utils

# Load the constants.json file that is in the same directory as this script
current_dir = os.path.dirname(os.path.abspath(__file__))
constants_path = os.path.join(current_dir, "constants.json")
try:
    with open(constants_path, "r") as f:
        LLM = json.load(f)
except FileNotFoundError:
    LLM = {}
    print(f"Warning: constants.json not found at {constants_path}. LLM settings will be empty.")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

if GEMINI_API_KEY:
    _client = genai.Client(api_key=GEMINI_API_KEY)
    _models = []
    try:
        _models = [str(model.name).replace("models/", "") for model in _client.models.list()]
    except Exception as e:
        print(f"Error fetching models from Gemini API: {str(e)}")

# The class RefreshLLM only focus is to reload the LLM json Variable.
class RefreshLLM:        
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "Enabled": ("BOOLEAN", {"default": False}),
            },
        }
    RETURN_TYPES = ("BOOLEAN",)
    RETURN_NAMES = ("Refreshed",)
    FUNCTION = "refresh_llm"
    CATEGORY = "JeffisNotHere / API"

    def refresh_llm(self, Enabled=False):
        if Enabled:
            try:
                global LLM
                with open(constants_path, "r") as f:
                    LLM = json.load(f)
                return (True,)
            except Exception as e:
                print(f"Error refreshing LLM: {str(e)}")
        return (False,)

class GeminiHelper:
    @staticmethod
    def json_schema_to_genai_schema(json_schema: Dict[str, Any]) -> types.Schema:
        """Convert a JSON schema to types.Schema format"""
        def _convert_schema(schema: Dict[str, Any]) -> types.Schema:
            schema_type = {
                "string": types.Type.STRING,
                "integer": types.Type.INTEGER,
                "array": types.Type.ARRAY,
                "object": types.Type.OBJECT,
                "boolean": types.Type.BOOLEAN,
            }.get(schema.get("type"), types.Type.STRING) # type: ignore
            
            result = types.Schema(type=schema_type)
            
            if "description" in schema:
                result.description = schema["description"]
            
            if "enum" in schema:
                result.enum = schema["enum"]
            
            if "properties" in schema:
                result.properties = {
                    k: _convert_schema(v) 
                    for k, v in schema["properties"].items()
                }
            
            if "items" in schema:
                result.items = _convert_schema(schema["items"])
            
            if "required" in schema:
                result.required = schema["required"]
            
            return result
        
        return _convert_schema(json_schema)

    @staticmethod
    def generate_structured_output(
        prompt: Optional[str],
        filetosend: Any, # Can be str (filepath), bytes, PIL.Image, np.ndarray, torch.Tensor
        api_key: str,
        json_schema: Dict[str, Any],
        system_instruction: Optional[str] = None,
        model: str = "gemini-2.0-flash-lite"
    ) -> Dict[str, Any]:
        """Generate structured output from Gemini using the provided schema"""
        global _client, _models
        try:
            if not api_key:
                client = _client
            else:
                client = genai.Client(api_key=api_key)
            
            parts = []

            if filetosend is not None:
                # Ensure it's a list (even if a single file is passed)
                if not isinstance(filetosend, list):
                    filetosend = [filetosend]
                
                # Limit to maximum 10 files
                for i, f in enumerate(filetosend[:10], start=1):
                    base64_data, mime_type = utils.encode_data_to_base64_with_mime(f)
                    if base64_data and mime_type:
                        parts.append(
                            types.Part.from_bytes(
                                mime_type=mime_type,
                                data=base64.b64decode(base64_data)  # Decode base64 string back to bytes
                            )
                        )
                    else:
                        print(f"Warning: Could not process file #{i}. It will not be included in the request.")


            if prompt:
                parts.append(types.Part.from_text(text=prompt))

            if not parts:
                print("Error: No prompt text or file provided for content generation.")
                return {}

            contents = [
                types.Content(
                    role="user",
                    parts=parts,
                )
            ]
            
            config = types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=GeminiHelper.json_schema_to_genai_schema(json_schema),
            )

            if not _models:
                print("Error: No models available in the Gemini client.")
                return {}
            
            if model not in _models:
                print(f"Error: Model '{model}' not found in available models.")
                return {}
            # If system instruction is provided, add it to the config
            if system_instruction and isinstance(system_instruction, str):
                system_instruction = system_instruction.strip()
            if not system_instruction:
                system_instruction = LLM.get("DefaultSystemInstruction", {}).get("Instruction", "")
            
            if system_instruction:
                config.system_instruction = [
                    types.Part.from_text(text=system_instruction)
                ]

            response = client.models.generate_content(
                model=model,
                contents=contents, # type: ignore
                config=config
            )

            if response.text:
                return json.loads(response.text)
            return {}
            
        except Exception as e:
            print(f"Error in Gemini communication: {str(e)}")
            return {}

# --- Base Class / Factory Function for Gemini ConfyUi Nodes ---
# This approach uses a factory function to create classes dynamically,
# which is flexible for ConfyUI nodes where class attributes are important.

def create_gemini_api_node(
    node_name: str,
    default_prompt: str,
    output_return_types: Tuple[str, ...],
    output_return_names: Tuple[str, ...],
    function_name: str,
    category: str,
    llm_schema_key: str,
    llm_instruction_key: str,
    response_processor: Callable[[Dict[str, Any], str, Any], Tuple[Any, ...]],
    has_image_input: bool = False,
    extra_input_types: Optional[Dict[str, Any]] = None # For additional inputs beyond Prompt/API Key/Images
) -> Type[Any]: # Returns a class type
    """
    Factory function to create ConfyUi nodes for different Gemini API interactions.

    Args:
        node_name (str): The name of the class to be created (e.g., "AceLyricsFromGoogle").
        default_prompt (str): The default text for the 'Prompt' input.
        output_return_types (Tuple[str, ...]): Tuple of output types for RETURN_TYPES.
        output_return_names (Tuple[str, ...]): Tuple of output names for RETURN_NAMES.
        function_name (str): The name of the function attribute (e.g., "get_lyrics").
        category (str): The category string for the node (e.g., "JeffisNotHere / API").
        llm_schema_key (str): The key in the LLM dict for the default JSON schema.
        llm_instruction_key (str): The key in the LLM dict for the default system instruction.
        response_processor (Callable): A function that takes the Gemini API response (dict),
                                       the original prompt, and image input,
                                       and returns the processed tuple of output values.
        has_image_input (bool): Whether this node should have an 'Images' input.
        extra_input_types (Optional[Dict]): A dictionary for additional INPUT_TYPES beyond the common ones.

    Returns:
        Type[Any]: A dynamically created ConfyUi node class.
    """

    class BaseGeminiNode:
        # Common class attributes
        RETURN_TYPES = output_return_types
        RETURN_NAMES = output_return_names
        FUNCTION = function_name
        CATEGORY = category

        def __init__(self):
            # Placeholder for any specific initializations for the node
            # For AceLyricsFromGoogle, this would be self.SECTION_BPL
            self.node_specific_init() # Call a method that can be overridden

        def node_specific_init(self):
            """Override this method in the generated class for specific initializations."""
            pass

        @classmethod
        def INPUT_TYPES(cls):
            global _models
            required = {
                "Prompt": ("STRING", {"default": default_prompt, "multiline": True}),
            }
            optional = {
                "api_key": ("STRING", {"default": "", "password": True}),
                "Enabled": ("BOOLEAN", {"default": False}),
                "Force": ("BOOLEAN", {"default": False}), # Force the refresh
                "custom_schema": ("STRING", {"default": "", "multiline": True}),
                "custom_instruction": ("STRING", {"default": "", "multiline": True}),
            }
            if has_image_input:
                optional["Images"] = ("IMAGE",)

            if _models:
                optional["model"] = (["gemini-2.0-flash-lite"] + _models,)
            else:
                optional["model"] = (["gemini-2.0-flash-lite"],)
            
            # Merge any extra input types
            if extra_input_types:
                for key, value in extra_input_types.items():
                    if key in required:
                        print(f"Warning: '{key}' in extra_input_types is overriding a required input.")
                        required[key] = value
                    elif key in optional:
                        print(f"Warning: '{key}' in extra_input_types is overriding an optional input.")
                        optional[key] = value
                    else:
                        optional[key] = value # Add as new optional input

            return {"required": required, "optional": optional}

        def _execute_gemini_request(self, Prompt, api_key, Images, Enabled, custom_schema, custom_instruction, **kwargs):
            """Handles the common Gemini API request logic."""
            global GEMINI_API_KEY, LLM
            empty_response_tuple = tuple(["" for _ in self.RETURN_TYPES]) # Create empty tuple based on defined return types
            if not api_key and not GEMINI_API_KEY:
                print("Error: No API key provided for Gemini API.")
                return empty_response_tuple
            if not Enabled:
                return empty_response_tuple
            
            try:
                schema = json.loads(custom_schema) if custom_schema else LLM.get(llm_schema_key, {}).get("Schema", {})
                instruction = custom_instruction if custom_instruction else LLM.get(llm_instruction_key, {}).get("Instruction", "")

                if isinstance(instruction, dict): 
                    instruction = ""

                response = GeminiHelper.generate_structured_output(
                    prompt=Prompt,
                    filetosend=Images if has_image_input else None, # Pass Images only if node has it
                    api_key=api_key,
                    json_schema=schema,
                    system_instruction=instruction
                )

                if not response:
                    return empty_response_tuple
                
                # Use the provided response_processor function
                return response_processor(response, Prompt, Images, **kwargs) # Pass kwargs for custom logic

            except Exception as e:
                print(f"Error in {self.FUNCTION} node: {str(e)}")
                return empty_response_tuple

        @classmethod
        def IS_CHANGED(cls, **kwargs):
            if not kwargs.get("Enabled", False):
                return 0
            if kwargs.get("Force", False):
                return float("NaN")
            
            return 0 # Indicate no change if disabled


    # Dynamically set the name of the class
    GeneratedClass = type(node_name, (BaseGeminiNode,), {})

    # Define the actual function for the node (e.g., get_lyrics, get_prompt)
    # This function will call the _execute_gemini_request method
    def node_function(self, Prompt: str = "", api_key: str = "", Images: Any = None, Enabled: bool = False, custom_schema: str = "", custom_instruction: str = "", **kwargs: Any) -> Tuple[Any, ...]:
        return self._execute_gemini_request(Prompt, api_key, Images, Enabled, custom_schema, custom_instruction, **kwargs)

    setattr(GeneratedClass, function_name, node_function)

    return GeneratedClass

# --- Define specific node processors and then create the nodes ---

# 1. Processor for AceLyricsFromGoogle
def process_lyrics_response(response: Dict[str, Any], prompt: str, images: Any, **kwargs) -> Tuple[Any, ...]:
    """Processes the Gemini response for the AceLyricsFromGoogle node."""
    # This needs the SECTION_BPL logic from the original class
    # For now, let's embed a simplified _format_lyrics here or pass SECTION_BPL
    # A better way might be to pass the entire self object or specific methods.
    # For simplicity, let's copy the logic or ensure section_bpl is available.

    # This part was self.SECTION_BPL in the original class
    SECTION_BPL_LOOKUP = {
        'intro': 6,
        'verse': 5,
        'chorus': 6,
        'bridge': 5,
        'outro': 8
    }

    def _format_lyrics_internal(lyrics_array, tempo_val=130):
        total_beats = 0
        lyrics_str = ""
        for section in lyrics_array:
            section_type = section.get('section_type', 'outro').lower()
            lines_in_section = section.get('lines', [])
            num_lines = len(lines_in_section)
            
            if num_lines == 0:
                continue

            bpl = SECTION_BPL_LOOKUP.get(section_type, SECTION_BPL_LOOKUP['outro'])
            total_beats += num_lines * bpl * 1.3

            lyrics_str += f"[{section_type}]\n"
            for line in lines_in_section:
                lang_id = line.get('lang_id', '')
                if lang_id and lang_id != 'en':
                    lyrics_str += f"[{lang_id}]"
                lyrics_str += f"{line.get('text', '')}\n"
            lyrics_str += "\n"

        secondsDuration = 0.0
        if tempo_val > 0: 
            seconds_per_beat = 60 / float(tempo_val)
            secondsDuration = total_beats * seconds_per_beat
        
        return lyrics_str.strip(), secondsDuration

    music_metadata = response.get('music_metadata', {})

    title = music_metadata.get('title', 'untitled')
    main_language = music_metadata.get('language_primary', 'en')
    genre = music_metadata.get('genre', 'unknown')
    mood = music_metadata.get('mood', 'unknown')
    
    tempo_from_metadata = music_metadata.get('tempo_bpm', 60)
    tempo = 60
    try:
        tempo = float(tempo_from_metadata)
    except (ValueError, TypeError):
        tempo = 60.0
    
    vocal_type = music_metadata.get('vocal_type', 'unknown')
    filename = f"audio/{main_language}/{genre}/[{vocal_type}][{mood}][{int(tempo)}bpm] {title}"

    lyrics_str, secondsDuration = _format_lyrics_internal(response.get('lyrics', []), tempo_val=int(tempo))
    
    tags_str = ", ".join(response.get('tags', []))

    return (
        tags_str,
        lyrics_str,
        title,
        main_language,
        genre,
        mood,
        tempo,
        vocal_type,
        filename,
        secondsDuration,
    )

# 2. Processor for PromptGeneratorFromGoogle
def process_prompt_response(response: Dict[str, Any], prompt: str, images: Any, **kwargs) -> Tuple[Any, ...]:
    """Processes the Gemini response for the PromptGeneratorFromGoogle node."""
    positive_prompt = response.get('positive_prompt', prompt)
    positive_tags = response.get('positive_tags', '')
    negative_prompt = response.get('negative_prompt', '')
    prompt_type = response.get('prompt_type', 'realism')
    full_positive = f"{positive_prompt}, {positive_tags}"
    
    return (
        positive_prompt,
        positive_tags,
        negative_prompt,
        prompt_type,
        full_positive,
    )

# --- Create the specific ConfyUi Nodes using the factory function ---

AceLyricsFromGoogle = create_gemini_api_node(
    node_name="AceLyricsFromGoogle",
    default_prompt="Create an EDM track with English lyrics. Female vocals, fast tempo (130 bpm), uplifting, perfect for dance floors.",
    output_return_types=("STRING", "STRING", "STRING", "STRING", "STRING", "STRING", "FLOAT", "STRING", "STRING", "FLOAT",),
    output_return_names=("Tags", "Lyrics", "Title", "MainLanguage", "Genre", "Mood", "Tempo", "Type", "FileName", "Duration",),
    function_name="get_lyrics",
    category="JeffisNotHere / API",
    llm_schema_key="MusicGenerator", # This will look for LLM["MusicGenerator"]["Schema"]
    llm_instruction_key="MusicGenerator", # This will look for LLM["MusicGenerator"]["Instruction"]
    response_processor=process_lyrics_response,
    has_image_input=True # AceLyricsFromGoogle can take images
)

PromptGeneratorFromGoogle = create_gemini_api_node(
    node_name="PromptGeneratorFromGoogle",
    default_prompt="Generate a Ghibli like cat eating a mouse.",
    output_return_types=("STRING", "STRING", "STRING", "STRING", "STRING",),
    output_return_names=("Positive", "Tags", "Negative", "Type", "FullPositive",),
    function_name="get_prompt",
    category="JeffisNotHere / API",
    llm_schema_key="SDPromptGenerator",
    llm_instruction_key="SDPromptGenerator",
    response_processor=process_prompt_response,
    has_image_input=True # PromptGeneratorFromGoogle can also take images
)

BGMGeneratorFromGoogle = create_gemini_api_node(
    node_name="BGMGeneratorFromGoogle",
    default_prompt="Generate a gloomy background music for a horror game.",
    output_return_types=("STRING", "STRING", "STRING", "STRING", "STRING", "STRING", "FLOAT", "STRING", "STRING", "FLOAT",),
    output_return_names=("Tags", "Lyrics", "Title", "MainLanguage", "Genre", "Mood", "Tempo", "Type", "FileName", "Duration",),
    function_name="get_bgm",
    category="JeffisNotHere / API",
    llm_schema_key="BGMGenerator", # Reusing the music schema for BGM, adjust if a specific BGM schema is needed
    llm_instruction_key="BGMGenerator", # Reusing the music instruction, adjust if a specific BGM instruction is needed
    response_processor=process_lyrics_response, # Reusing the lyrics processor, adjust if BGM needs different processing
    has_image_input=True
)

PromptEngineerFromGoogle = create_gemini_api_node(
    node_name="PromptEngineerFromGoogle",
    default_prompt="Improve this prompt: 'A cat'",
    output_return_types=("STRING", "STRING",),
    output_return_names=("Instruction", "ExtruturedOutput",),
    function_name="engineer_prompt",
    category="JeffisNotHere / API",
    llm_schema_key="PromptEngineer",
    llm_instruction_key="PromptEngineer",
    response_processor=lambda response, prompt, images, **kwargs: (response.get("instruction", ""), json.dumps(response.get("structured_output", {}), indent=4)),
    has_image_input=True
)


NODE_CLASS_MAPPINGS = {
    "Jeff - Refresh LLM Constants 2": RefreshLLM,
    "Jeff - Make Ace Music Lyrics With Gemini 2": AceLyricsFromGoogle,
    "Jeff - Make Background Music Lyrics With Gemini 2": BGMGeneratorFromGoogle,
    "Jeff - Full POS/NEG/Tags With Gemini 2": PromptGeneratorFromGoogle,
    "Jeff - Prompt Engineering With Gemini 2": PromptEngineerFromGoogle,
}
