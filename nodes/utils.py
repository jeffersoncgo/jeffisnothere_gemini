import os
import string
import random
import re
import regex
import sys
import base64
import mimetypes
import hashlib
import io
import torch
import numpy as np
from collections import Counter
from datetime import datetime
from typing import Iterable
from PIL import Image
from typing import Tuple, Optional, Any




COMPARE_FUNCTIONS = {
    "a == b": lambda a, b: a == b,
    "a != b": lambda a, b: a != b,
    "a < b": lambda a, b: a < b,
    "a > b": lambda a, b: a > b,
    "a <= b": lambda a, b: a <= b,
    "a >= b": lambda a, b: a >= b,
}

# class AnyType(str):
#     def __ne__(self, __value: object) -> bool:
#         return False

class AnyType(str):
    def __eq__(self, __value: object) -> bool:
        return True

    def __hash__(self) -> int:
        return 1

    def __ne__(self, __value: object) -> bool:
        return False

Any = AnyType("*")

class DefaultValue:
    def __init__(self, var):
        self.var = var
        self.type_defaults = {
            str: "",
            int: 0,
            float: 0.0,
            bool: False,
            list: [],
            dict: {},
            tuple: (),
            bytes: b"",
        }

    def get_default_value(self):
        itype = type(self.var)
        return self.type_defaults.get(itype, None)
    
def GetDefaultValue(var):
    return DefaultValue(var).get_default_value()

def RandomInteger(Min = 0, Max = sys.maxsize):
    return random.randint(Min, Max)

def RandomFloat(Min = 0, Max = sys.maxsize):
    return random.uniform(Min, Max)

def RandomBoolean():
    return random.choice([True, False])

def RandomString(Length = 10):
    return ''.join(random.choice(string.ascii_letters) for i in range(Length))

def RandomList(Length = 10):
    return [RandomString() for i in range(Length)]

def contains_words(input_string, words):
    regexp = re.compile('|'.join(map(re.escape, words)), re.IGNORECASE)
    return bool(regexp.search(input_string))

def has_letters(input_string):
    if not isinstance(input_string, str):
        return False
    # Use the isalpha() method to check if the string has letters
    return any(char.isalpha() for char in input_string)

def treatArray(array, func):
    narray = [s for s in array if func(s)]
    return narray

def removeemptys(array):
    filtered_list = [s for s in array if s.strip() != ""]
    return filtered_list

def treatbackslash(string):
    if not isinstance(string, str):
        return string
    return string.replace("\\", "\\\\")

def treatnewline(string):
    if not isinstance(string, str):
        return string
    return string.replace("\n", "\\n")

def treattabs(string):
    if not isinstance(string, str):
        return string
    return string.replace("\t", "\\t")

def treatquotes(string):
    if not isinstance(string, str):
        return string
    return string.replace("\"", "\\\"")

def treatdoublequotes(string):
    if not isinstance(string, str):
        return string
    return string.replace("'", "\\'")

def treatbackticks(string):
    if not isinstance(string, str):
        return string
    return string.replace("`", "\\`")

def treatdollar(string):
    if not isinstance(string, str):
        return string
    return string.replace("$", "\\$")

def treathash(string):
    if not isinstance(string, str):
        return string
    return string.replace("#", "\\#")

def treatpercent(string):
    if not isinstance(string, str):
        return string
    return string.replace("%", "\\%")

def removeLineBreak(string):
    if not isinstance(string, str):
        return string
    return string.replace("\n", "\\n")

def treatString(string):
    if not isinstance(string, str):
        return string
    string = treatbackslash(string)
    string = treatnewline(string)
    string = treattabs(string)
    string = treatquotes(string)
    string = treatdoublequotes(string)
    string = treatbackticks(string)
    # string = treatdollar(string)
    # string = treathash(string)
    # string = treatpercent(string)
    return string

def remove_strings_without_letters(string_list):
    return treatArray(string_list, has_letters)

def has_common_failures(input_string):
    # Check for common issues like URLs and phrases with only symbols
    if re.search(r'\b(?:https?|ftp)://\S+', input_string):
        return False
    return has_letters(input_string)

def remove_strings_with_common_failures(string_list):
    return treatArray(string_list, has_common_failures)

def CommonPrompt(PromptList, MostCommom = True):
     # Tokenize the phrases into words and create a list of all words
    all_words = ' '.join(PromptList).split()
    
    # Count the frequency of each word in all phrases
    word_counts = Counter(all_words)
    
    # Find the most common words
    most_common_words = word_counts.most_common()
    
    # Get the most common word
    most_common_word, most_common_word_count = most_common_words[0]
    
    # Initialize variables to keep track of the best prompt and its score
    if MostCommom:
        best_prompt = ""
        best_score = 0
    else:
        best_prompt = PromptList[0]
        best_score = score = sum(word_counts[word] for word, _ in most_common_words if word in best_prompt)

    # Iterate through the prompts
    for prompt in PromptList:
        if not ValidString(prompt):
            continue
        # Calculate the score for the prompt by summing the counts of common words
        score = sum(word_counts[word] for word, _ in most_common_words if word in prompt)
        
        # Update the best prompt if the current prompt comply with the MostCommom Boolean
        if (score > best_score and MostCommom) or (score < best_score and not MostCommom):
            best_prompt = prompt
            best_score = score
    
    return best_prompt

def get_timestamp(time_format):
    now = datetime.now()
    try:
        timestamp = now.strftime(time_format)
    except:
        timestamp = now.strftime("%Y-%m-%d-%H%M%S")

    return timestamp

def make_pathname(filename, seed, modelname, counter, time_format):
    filename = filename.replace("%date", get_timestamp("%Y-%m-%d"))
    filename = filename.replace("%time", get_timestamp(time_format))
    filename = filename.replace("%model", modelname)
    filename = filename.replace("%seed", str(seed))
    filename = filename.replace("%counter", str(counter))
    return filename

def replacetags(text):
    text = text.replace("%date", get_timestamp("%Y-%m-%d"))
    text = text.replace("%time", get_timestamp("%%H%M%S"))
    text = text.replace("%datetime", get_timestamp("%Y-%m-%d-%H%M%S"))
    text = text.replace("%year", get_timestamp("%Y"))
    text = text.replace("%month", get_timestamp("%m"))
    text = text.replace("%day", get_timestamp("%d"))
    text = text.replace("%hour", get_timestamp("%H"))
    text = text.replace("%minute", get_timestamp("%M"))
    text = text.replace("%second", get_timestamp("%S"))
    return text


def make_filename(filename, seed, modelname, counter, time_format):
    filename = make_pathname(filename, seed, modelname, counter, time_format)

    return get_timestamp(time_format) if filename == "" else filename

def force_directories(path):
    if not os.path.exists(path.strip()):
        print(f'The path `{path.strip()}` specified doesn\'t exist! Creating directory.')
        os.makedirs(path, exist_ok=True)

def ValidString(string):
    if not isinstance(string, str):
        return False
    if not string or string == "" or string == "undefined":
        return False
    return True

#Code from Video helper Suite
def get_sorted_dir_files_from_directory(directory: str, skip_first_images: int=0, select_every_nth: int=1, extensions: Iterable=None): # type: ignore
    directory = directory.strip()
    dir_files = os.listdir(directory)
    dir_files = sorted(dir_files)
    dir_files = [os.path.join(directory, x) for x in dir_files]
    dir_files = list(filter(lambda filepath: os.path.isfile(filepath), dir_files))
    # filter by extension, if needed
    if extensions is not None:
        extensions = list(extensions)
        new_dir_files = []
        for filepath in dir_files:
            ext = "." + filepath.split(".")[-1]
            if ext.lower() in extensions:
                new_dir_files.append(filepath)
        dir_files = new_dir_files
    # start at skip_first_images
    dir_files = dir_files[skip_first_images:]
    dir_files = dir_files[0::select_every_nth]
    return dir_files

# modified from https://stackoverflow.com/questions/22058048/hashing-a-file-in-python
def calculate_file_hash(filename: str, hash_every_n: int = 1):
    h = hashlib.sha256()
    b = bytearray(10*1024*1024) # read 10 megabytes at a time
    mv = memoryview(b)
    with open(filename, 'rb', buffering=0) as f:
        i = 0
        # don't hash entire file, only portions of it if requested
        while n := f.readinto(mv):
            if i%hash_every_n == 0:
                h.update(mv[:n])
            i += 1
    return h.hexdigest()

def modify_dict(input_dict, function):
    for key, value in input_dict.items():
        input_dict[key] = function(value)  # Example: Convert to uppercase
    return input_dict

def extract_json_using_regex(json_string):
    # Extract JSON from a string using regex with recursive patterns
    json_pattern = r"\{(?:[^{}]|(?R))*\}"
    json_match = regex.search(json_pattern, json_string)
    if json_match:
        return json_match.group()
    return None

def _open_file_and_get_bytes(file_path: str) -> Tuple[bytes | None, str | None]:
    """
    Internal helper to read a file's content and guess its MIME type.
    This function acts as the "open_file" utility the user requested.
    """
    if not os.path.exists(file_path):
        print(f"Error: File not found at '{file_path}'")
        return None, None
    
    if not os.path.isfile(file_path):
        print(f"Error: Path '{file_path}' is a directory, not a file.")
        return None, None

    mime_type, _ = mimetypes.guess_type(file_path)
    if mime_type is None:
        print(f"Warning: Could not determine MIME type for '{file_path}'. Defaulting to 'application/octet-stream'.")
        mime_type = "application/octet-stream"

    try:
        with open(file_path, "rb") as f:
            file_content_bytes = f.read()
            return file_content_bytes, mime_type
    except Exception as e:
        print(f"An error occurred while reading file '{file_path}': {e}")
        return None, None
    
def _process_image_input(
    image_input: Any, # Any for potential torch.Tensor # type: ignore
    output_format: Optional[str] = None # e.g., 'JPEG', 'PNG', 'WEBP'
) -> Tuple[bytes | None, str | None]:
    """
    Internal helper to convert PIL Image, NumPy array, or torch.Tensor
    into image bytes and determine its MIME type.
    """
    img_pil: Optional[Image.Image] = None
    mime_type: Optional[str] = None
    actual_output_format: Optional[str] = output_format

    if isinstance(image_input, Image.Image):
        img_pil = image_input
    elif isinstance(image_input, np.ndarray):
        if image_input.ndim == 4: # Batch dimension sometimes present in tensors
            img_np = image_input[0] # Take the first image in the batch
        else:
            img_np = image_input

        img_np_uint8 = (img_np * 255).astype(np.uint8)

        if img_np_uint8.shape[-1] == 4: # RGBA
            img_pil = Image.fromarray(img_np_uint8, 'RGBA')
            if actual_output_format is None: actual_output_format = 'PNG'
            mime_type = 'image/png'
        elif img_np_uint8.shape[-1] == 3: # RGB
            img_pil = Image.fromarray(img_np_uint8, 'RGB')
            if actual_output_format is None: actual_output_format = 'JPEG'
            mime_type = 'image/jpeg'
        elif img_np_uint8.shape[-1] == 1: # Grayscale (Luminance)
            img_pil = Image.fromarray(img_np_uint8.squeeze(-1), 'L')
            if actual_output_format is None: actual_output_format = 'PNG'
            mime_type = 'image/png'
        else:
            print(f"Error: Unsupported NumPy array channel count: {img_np_uint8.shape[-1]}. Expected 1, 3, or 4.")
            return None, None
    elif torch is not None and isinstance(image_input, torch.Tensor):
        if image_input.dim() == 4: # Assuming BATCH, H, W, C
            img_np = image_input[0].cpu().numpy()
        elif image_input.dim() == 3: # Assuming H, W, C or C, H, W
            if image_input.shape[0] in [1, 3, 4] and image_input.shape[0] < image_input.shape[1]:
                 # Likely CHW format, permute to HWC
                img_np = image_input.permute(1, 2, 0).cpu().numpy()
            else: # Assume HWC
                img_np = image_input.cpu().numpy()
        else:
            print(f"Error: Unsupported torch.Tensor dimensions: {image_input.dim()}")
            return None, None
        
        # Recursively call this helper with the numpy array
        return _process_image_input(img_np, output_format)
    else:
        print(f"Error: Unsupported image_input type: {type(image_input)}.")
        return None, None

    if img_pil is None:
        return None, None

    if actual_output_format is None:
        actual_output_format = 'PNG' 
        if mime_type is None: mime_type = 'image/png' 

    buffered = io.BytesIO()
    try:
        if actual_output_format == 'JPEG' and img_pil.mode == 'RGBA':
            img_pil.convert('RGB').save(buffered, format=actual_output_format)
        else:
            img_pil.save(buffered, format=actual_output_format)
        
        image_bytes = buffered.getvalue()
        return image_bytes, mime_type
    except Exception as e:
        print(f"An error occurred while encoding the image: {e}")
        return None, None

def encode_data_to_base64_with_mime(
    data_input: Any, # Any for torch.Tensor # type: ignore
    mime_type_hint: Optional[str] = None, 
    image_output_format: Optional[str] = None
) -> Tuple[str | None, str | None]:
    """
    Encodes various types of data inputs (file path, raw bytes, PIL Image, NumPy array, torch.Tensor)
    to Base64 and determines its MIME type.

    Args:
        data_input (str | bytes | PIL.Image.Image | np.ndarray | torch.Tensor):
            The data to be encoded. Can be:
            - A string representing a file path.
            - Raw bytes data.
            - A PIL.Image.Image object.
            - A NumPy array (expected as image data).
            - A torch.Tensor (expected as image data, if torch is installed).
        mime_type_hint (str, optional): A MIME type to use, especially if `data_input` is raw bytes
                                        and its type cannot be inferred, or to override auto-detection.
        image_output_format (str, optional): For image inputs, the desired output image format
                                              (e.g., 'JPEG', 'PNG', 'WEBP'). If None, guessed.

    Returns:
        tuple[str | None, str | None]: A tuple containing:
            - The Base64 encoded string, or None if an error occurs.
            - The MIME type, or None if it cannot be determined or an error occurs.
    """
    raw_bytes: Optional[bytes] = None
    mime_type: Optional[str] = mime_type_hint

    try:
        if isinstance(data_input, str):  # Assume it's a file path
            raw_bytes, detected_mime = _open_file_and_get_bytes(data_input)
            if detected_mime:
                mime_type = detected_mime # Prioritize detected mime over hint if hint is None

        elif isinstance(data_input, (Image.Image, np.ndarray)) or (torch is not None and isinstance(data_input, torch.Tensor)):
            raw_bytes, detected_mime = _process_image_input(data_input, image_output_format)
            if detected_mime:
                mime_type = detected_mime

        elif isinstance(data_input, bytes): # Raw bytes provided
            raw_bytes = data_input
            if mime_type is None:
                print("Warning: Raw bytes provided without a mime_type_hint. Defaulting to 'application/octet-stream'.")
                mime_type = "application/octet-stream"
        else:
            print(f"Error: Unsupported data_input type: {type(data_input)}")
            return None, None

        if raw_bytes is None or mime_type is None:
            return None, None

        base64_encoded_data = base64.b64encode(raw_bytes)
        base64_string = base64_encoded_data.decode('utf-8')
        
        return base64_string, mime_type

    except Exception as e:
        print(f"An unexpected error occurred during encoding: {e}")
        return None, None