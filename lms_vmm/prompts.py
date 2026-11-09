import os
import sys
import re
import fnmatch
import time
from pathlib import Path
from typing import Literal, Iterable, Callable

__all__ = ["prompt_yes_no", "prompt_selection", "prompt_enum", "prompt_bool", "prompt_int", "prompt_float", "prompt_path", "input_options", "input_add_options", "prompt_regex"]

type InputFunction = Callable[[str], str]

def prompt_yes_no(message: str, force: bool):
    if force: return True
    while True:
        try:
            accept = input(message + ' Y/N ').strip().lower()
        except EOFError:
            print("\nNo interactive input available. Use '--force' to disable prompts.")
            exit(1)

        if accept in ('y', 'yes'):
            return True
        elif accept in ('n', 'no'):
            return False
        else:
            print("Please enter Y or N.")

def prompt_selection(label: str, prompt: str, options: Iterable[str], wildcard: bool=False, default: str=None, showOptions: bool=True) -> list[str] | None:
    
    if showOptions:
        print(f"\nAvailable {label}:")    
        for option in options:
            if option == default:
                print(f" - *{option}*")
            else:
                print(f" - {option}")
                
    if sys.platform == "win32":
        selected = input_add_options(prompt, options, wildcard)
        if not selected:
            if default:
                append_to_line_above(prompt, ", ".join(default))
            return default
        return selected
                
    while True:
        answer = input(prompt).strip()

        if not answer:
            if default:
                append_to_line_above(prompt, ", ".join(default))
            return default

        selected = {
            item.strip()
            for item in answer.split(",")
            if item.strip()
        }

        if wildcard:
            matched = {
                option
                for option in options
                if any(
                    fnmatch.fnmatchcase(option, pattern)
                    for pattern in selected
                )
            }

            invalid = {
                pattern
                for pattern in selected
                if not any(
                    fnmatch.fnmatchcase(option, pattern)
                    for option in options
                )
            }
            
        elif len(selected) == 1:
            test_name = next(iter(selected))
            if test_name not in options:
                print(f"Unknown {label}: {test_name}")
                continue
            return selected
            
        else:
            matched = selected & set(options)
            invalid = selected - set(options)

        if invalid:
            print(f"Unknown {label}: {', '.join(sorted(invalid))}")
            
        if len(matched) == 0:
            continue

        return matched

def prompt_enum(label: str, options: Iterable[str], default: str=None, allow_empty: bool = None, print_options: bool = True) -> str:
    if not options:
        sys.stderr.write(f"Prompt {label} has no available options!\n")
        return None
    
    if allow_empty is None:
        allow_empty = default is not None
    
    if print_options:
        print(f"\nAvailable {label}:")
        for option in options:
            if option == default:
                print(f" - *{option}")
            else:
                print(f" - {option}")
    
    print("\nUse ⬆⬇ Keys to select options")
    prompt = f"\nEnter {label} (Enter for default):"
    
    while True:
        answer = input_options(prompt, options, default).strip()

        if not answer:
            if default:
                append_to_line_above(prompt, str(default))
                return default
            if allow_empty:
                return None

        if options and answer not in options:
            print(f"Unknown {label}: {answer}")
        else:
            return answer

def prompt_bool(message: str, default: str=None) -> bool:
    # Formulate a helpful default hint for the user prompt
    if default is True:
        default_str = "[Y/n]"
    elif default is False:
        default_str = "[y/N]"
    else:
        default_str = "[y/n]"

    # Maps common text answers to structural boolean values
    true_options = {"y", "yes", "true", "t", "1"}
    false_options = {"n", "no", "false", "f", "0"}

    while True:
        prompt = f"{message} {default_str}: "
        answer = input_options(prompt, ("True", "False")).strip().lower()

        # Handle the default case when the user hits Enter without typing
        if not answer:
            if default is not None:
                append_to_line_above(prompt, default)
                return default
            print("Please enter an answer (y or n).")
            continue

        # Evaluate the answer against standard truth/falsity options
        if answer in true_options:
            return True
        elif answer in false_options:
            return False
        else:
            print(f"Unknown option: '{answer}'. Please enter yes/no, y/n, or true/false.")

def prompt_int(label: str, min_val: int=None, max_val: int=None, default: int=None) -> int | None:
    # 1. Build the dynamic boundary message fragment
    bounds = []
    if min_val is not None:
        bounds.append(f"min: {min_val}")
    if max_val is not None:
        bounds.append(f"max: {max_val}")
    
    bounds_str = f" ({', '.join(bounds)})" if bounds else ""
    default_str = f" [default: {default}]" if default is not None else ""

    while True:
        # 2. Display the prompt with min, max, and default options
        prompt = f"Enter {label}{bounds_str}{default_str}: "
        answer = input(prompt).strip()

        # 3. Handle default case
        if not answer:
            if default is not None:
                append_to_line_above(prompt, default)
                return default
            print("A value is required.")
            continue

        # 4. Validate that the input is a number
        try:
            num = int(answer)
        except ValueError:
            print(f"Invalid input: '{answer}' is not a valid whole number.")
            continue

        # 5. Check min/max range boundaries
        if min_val is not None and num < min_val:
            print(f"Too low! Value must be at least {min_val}.")
        elif max_val is not None and num > max_val:
            print(f"Too high! Value must be at most {max_val}.")
        else:
            return num

def prompt_float(label: str, min_val: float=None, max_val: float=None, default: float=None) -> float:
    # 1. Build the dynamic boundary message fragment
    bounds = []
    if min_val is not None:
        bounds.append(f"min: {min_val}")
    if max_val is not None:
        bounds.append(f"max: {max_val}")
    
    bounds_str = f" ({', '.join(bounds)})" if bounds else ""
    default_str = f" [default: {default}]" if default is not None else ""

    while True:
        # 2. Display the prompt with min, max, and default options
        prompt = f"Enter {label}{bounds_str}{default_str}: "
        answer = input(prompt).strip()

        # 3. Handle default case
        if not answer:
            if default is not None:
                append_to_line_above(prompt, default)
                return default
            print("A value is required.")
            continue

        # 4. Validate that the input is a number
        try:
            num = float(answer)
        except ValueError:
            print(f"Invalid input: '{answer}' is not a valid floating point number.")
            continue

        # 5. Check min/max range boundaries
        if min_val is not None and num < min_val:
            print(f"Too low! Value must be at least {min_val}.")
        elif max_val is not None and num > max_val:
            print(f"Too high! Value must be at most {max_val}.")
        else:
            return num

def prompt_path(message: str, default: str=None, allowEmpty: bool=False, mustExist: bool=False, mode: Literal['d'] | Literal['f'] | None = None, extensions: list[str] = None, options: list[str] = None):
    # Type check: allow default to be None OR a string
    if default is not None and not isinstance(default, str):
        raise TypeError("default must be string or None")
    
    if mode is not None:
        if extensions and mode != 'f':
            raise ValueError(f"extensions require mode to be 'f'")
        if mode != 'd' and mode != 'f':
            raise ValueError(f"mode must be 'd', 'f', or None.")
    elif extensions:
        mode = 'f'
        
    if options:
        print("\nUse ⬆⬇ Keys to select options")
        prompt = ''
    else:
        prompt = '\n'
        
    if default is None:
        prompt += f"{message}: "
    else:
        prompt += f"{message} (Default: {default}): "
        allowEmpty = True
                
    while True:        
        if options:
            user_input = input_options(prompt, options).strip()
        else:
            user_input = input(prompt).strip()
        
        # Handle empty input
        if not user_input:
            if allowEmpty:
                # If a default path is returned, make sure it exists too
                if default:
                    append_to_line_above(prompt, default)
                    
                    if mustExist and not Path(default).exists():
                        print(f"\nError: The default path '{default}' does not exist!")
                        continue
                    
                    
                return default
            else:
                print("\nCannot be empty!")
                continue
        
        # --- Validate Fresh or Existing Path Syntax ---
        path_obj = Path(user_input)
        
        try:
            path_obj.resolve(strict=False) 
            
        except (OSError, ValueError):
            print(f"\nError: Path syntax is invalid or contains illegal characters: '{user_input}'")
            continue
        
        if mode == 'f':
            if user_input.endswith('/') or user_input.endswith('\\'):
                print(f"\nError: Expected filename")
                continue
        
        if mustExist:
            # File
            if mode == 'f':
                if not path_obj.is_file():
                    print(f"\nError: File does not exist")
                    continue
            
            # Directory
            elif mode == 'd':
                if not path_obj.is_dir():
                    print(f"\nError: Directory does not exist")
                    continue
            
            # System Entry (File or Directory)
            elif not path_obj.exists():
                print(f"\nError: Path does not exist")
                continue
            
        if extensions:
            if isinstance(extensions, list):
                if path_obj.suffix not in extensions:
                    print(f"\nError: Invalid extension, expected '{"', '".join(extensions)}'")
                    continue
            elif path_obj.suffix != extensions:
                print(f"\nError: Invalid extension, expected '{extensions}'")
                continue
                    
                
        # If it passes all checks, return the valid string path
        return user_input

def get_char_async(timeout: float=0.05) -> str:
    """Checks if a key is waiting asynchronously. 
    
    Returns "LEFT", "RIGHT", "UP", or "DOWN" for arrow keys, the character string for normal keys,
    an empty string "" for unhandled extended keys, or None if no key was pressed.
    """
    if os.name == 'nt':
        import msvcrt
        start = time.time()
        while time.time() - start < timeout:
            if msvcrt.kbhit():
                char = msvcrt.getwch()
                # Windows extended keys (like arrows) start with \x00 or \xe0
                if char in ("\x00", "\xe0"):  
                    next_char = msvcrt.getwch()
                    if next_char == "G": return "HOME"   # Home Key on Windows
                    if next_char == "O": return "END"    # End Key on Windows
                    if next_char == "S": return "DELETE"
                    if next_char == "H": return "UP"
                    if next_char == "P": return "DOWN"
                    if next_char == "K": return "LEFT"
                    if next_char == "M": return "RIGHT"
                    return "" # Other extended key
                return char
            time.sleep(0.01)
        return None
    else:
        import tty
        import termios
        import select
        
        if not sys.stdin.isatty():
            return sys.stdin.read(1)
            
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            rlist, _, _ = select.select([sys.stdin], [], [], timeout)
            if rlist:
                char = sys.stdin.read(1)
                # Unix arrow keys start with the escape character \x1b
                # Enhanced Unix block parsing both ANSI and Application sequences
                if char == '\x1b':
                    r, _, _ = select.select([sys.stdin], [], [], 0.01)
                    if r:
                        next_chars = sys.stdin.read(2)
                        if next_chars == '[A': return "UP"
                        if next_chars == '[B': return "DOWN"
                        if next_chars == '[D': return "LEFT"
                        if next_chars == '[C': return "RIGHT"
                        if next_chars == '[F': return "END"
                        if next_chars == '[H': return "HOME"  
                        
                        # Handle the extended 3-character ANSI layouts: '\x1b[3~' for Delete
                        if next_chars in ('[1', '[3', '[4'):
                            extra = sys.stdin.read(1)
                            if extra == '~':
                                if next_chars == '[3': return "DELETE"
                                if next_chars == '[1': return "HOME"  
                                if next_chars == '[4': return "END"   
                            return '\x1b' + next_chars + extra
                            
                        return '\x1b' + next_chars 
                return char
            return None
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

def append_to_line_above(original_string: str, text_to_append: str):
    # 1. Trim trailing whitespace from your prompt string
    trimmed_string = original_string.rstrip()
    
    # 2. Calculate the target column (+1 for right after text, +1 for 1-based indexing)
    target_column = len(trimmed_string) + 1
    
    # \0337         = Save current cursor position
    # \033[1A       = Move up 1 line
    # \033[{col}G   = Jump to the precise column
    # \0338         = Restore cursor position
    sys.stdout.write(f"\0337\033[1A\033[{target_column}G{text_to_append}\0338")
    sys.stdout.flush()

def get_terminal_height() -> int:
    """Returns the current window height to prevent overflow scrolling."""
    try:
        return os.get_terminal_size().lines
    except Exception:
        return 24

def get_posix_cursor_pos():
    if sys.platform == 'win32':
        import ctypes
        from ctypes import wintypes
        
        # STD_OUTPUT_HANDLE is -11
        h = ctypes.windll.kernel32.GetStdHandle(-11)
        class COORD(ctypes.Structure):
            _fields_ = [("X", ctypes.c_short), ("Y", ctypes.c_short)]
        class CONSOLE_SCREEN_BUFFER_INFO(ctypes.Structure):
            _fields_ = [
                ("dwSize", COORD),
                ("dwCursorPosition", COORD),
                ("wAttributes", ctypes.c_ushort),
                ("srWindow", ctypes.c_short * 4),
                ("dwMaximumWindowSize", COORD)
            ]
        csbi = CONSOLE_SCREEN_BUFFER_INFO()
        ctypes.windll.kernel32.GetConsoleScreenBufferInfo(h, ctypes.byref(csbi))
        return csbi.dwCursorPosition.X, csbi.dwCursorPosition.Y

        print("Current (Col, Row):", get_windows_cursor_pos())
    else:
        import tty, termios
        buf = ""
        stdin = sys.stdin.fileno()
        old_settings = termios.tcgetattr(stdin)
        try:
            tty.setraw(stdin)
            # Send device status report code to request cursor position
            sys.stdout.write("\x1b[6n")
            sys.stdout.flush()
            # Read the terminal response (looks like \x1b[row;colR)
            while not buf.endswith('R'):
                buf += sys.stdin.read(1)
        finally:
            termios.tcsetattr(stdin, termios.TCSADRAIN, old_settings)
        
        # Parse coordinates out of the raw response string
        try:
            res = buf.strip("\x1b[").strip("R").split(";")
            return int(res[1]), int(res[0]) # Returns (Col, Row)
        except:
            return (0, 0)


def input_options(prompt: str, options: list[str], default: str | None = None) -> str:
    # TODO: Test on linux and remove fallback
    if not options or sys.platform != "win32":
        return input(prompt)
        sys.stderr.write(f"Prompt {label} has no available options!\n")
        return None
    
    # ANSI escape sequences
    CLEAR_LINE = "\033[2K"
    CURSOR_UP = "\033[{}A"
    CURSOR_DOWN = "\033[{}B"
    CURSOR_LEFT = "\033[{}C"
    CURSOR_RIGHT = "\033[{}D"
    ABS_COLUMN = "\033[{}G"
    CLEAR_DOWN = "\033[J"
    
    if os.name == "nt":
        os.system("")
        
    # If prompt starts with newline, move to newline before replacing all
    if prompt[0] in ('\r', '\n'): print()        
    prompt = prompt.strip('\r\n').replace('\r', '').replace('\n', ' ')
    
    selection_chars = []
    prompt_count = len(prompt) + 1
    options_count = len(options)
    select_index = -1
    cursor_pos = 0
    options = list(options)
    
    try:
        # Draw the prompt
        sys.stdout.write(prompt)
        sys.stdout.flush()

        # TODO: Optimize
        while True:
            current_text = "".join(selection_chars)

            # Redraw the prompt
            sys.stdout.write("\033[1G" + CLEAR_LINE)
            sys.stdout.write(f"{prompt} {current_text}")
            sys.stdout.write(ABS_COLUMN.format(prompt_count + cursor_pos + 1))
            sys.stdout.flush()

            # Read input
            char = get_char_async(timeout=0.05)

            if char is None:
                continue

            if char in ("\r", "\n"):
                break

            elif char == "\x08":
                # Handle backspace
                if selection_chars:
                    selection_chars.pop()
                    cursor_pos -= 1
                    
            elif char == "DELETE":
                # Handle Delete
                x, y = get_posix_cursor_pos()
                col = x - len(prompt)
                if len(selection_chars) > col:
                    selection_chars.pop(col)
                    select_index = -1

            elif char == "\x03":
                # Handle Ctrl+C
                raise KeyboardInterrupt
            
            elif char in ("UP", "DOWN"):
                if select_index == -1:
                    if default:
                        select_index = options.index(default)
                    else:
                        select_index = 0 if char == "UP" else options_count - 1
                elif char == "UP":
                    select_index -= 1
                    if select_index < 0:
                        select_index = options_count - 1
                else:
                    select_index += 1
                    if select_index >= options_count:
                        select_index = 0
                selection_chars = list(options[select_index])
                cursor_pos = len(selection_chars)
                
            elif char in ("LEFT", "RIGHT"):
                x, y = get_posix_cursor_pos()
                
                if char == "LEFT":
                    if x > prompt_count:
                        # sys.stdout.write(CURSOR_LEFT.format(1))
                        cursor_pos -= 1
                else:
                    if x < prompt_count + len(current_text):
                        # sys.stdout.write(CURSOR_RIGHT.format(1))
                        cursor_pos += 1
                        
            elif char == "HOME":
                # sys.stdout.write(ABS_COLUMN.format(prompt_count))
                cursor_pos = 0
                
            elif char == "END":
                # sys.stdout.write(ABS_COLUMN.format(prompt_count) + len(current_text))    
                cursor_pos = len(current_text)
                
            elif char and ord(char) >= 32:
                # Append typed character
                selection_chars.append(char)
                select_index = -1
                cursor_pos += 1

    except KeyboardInterrupt:
        sys.stdout.write("\nCancelled.\n")
        sys.stdout.flush()
        raise
    
    print()
    return "".join(selection_chars)

def input_add_options(prompt: str, options: list[str], wildcard: bool = False, delimeter = ', ') -> list[str]:
    if not options:
        if sys.platform != "win32":
            print("[Warning] Prompt function only tested on windows, please report issue on github if your platform does not work properly.")
        
        return prompt_selection()
        return None
    
    invalid_option = next(iter([o for o in options if delimeter in o]), None)
    if invalid_option:
        raise ValueError(f"Delimeter '{delimeter}' found in option '{invalid_option}': Ensure options do not contain the delimeter")
    if wildcard and '*' in delimeter:
        raise ValueError(f"Delimeter '{delimeter}' cannot contain a * character while wildcard True.")
    
    # ANSI escape sequences
    CLEAR_LINE = "\033[2K"
    CURSOR_UP = "\033[{}A"
    CURSOR_DOWN = "\033[{}B"
    CURSOR_LEFT = "\033[{}C"
    CURSOR_RIGHT = "\033[{}D"
    ABS_COLUMN = "\033[{}G"
    CLEAR_DOWN = "\033[J"
    
    if os.name == "nt":
        os.system("")
        
    # If prompt starts with newline, move to newline before replacing all
    if prompt[0] in ('\r', '\n'): print()        
    prompt = prompt.strip('\r\n').replace('\r', '').replace('\n', ' ')
    
    def create_prompt():
        nonlocal prompt_count, options_count, remaining, prompt, new_prompt, cursor_pos, selected
        new_prompt = f"{prompt} {delimeter.join(selected)}" 
        if selected:
            new_prompt += ", "
        prompt_count = len(new_prompt) + 1
        options_count = len(remaining)
        cursor_pos = len(selection_chars)
    
    selection_chars: list = []
    new_prompt: str
    prompt_count: int
    options_count: int 
    select_index: int = -1
    cursor_pos: int = 0
    options = list(options)
    remaining: list[str] = options.copy()
    selected: list[str] = []
    
    create_prompt()
    
    def add_option(item):
        nonlocal selected, selection_chars, cursor_pos
        if wildcard and '*' in item:
            import fnmatch
        
            if any(fnmatch.fnmatch(o, item) for o in options):
                selected.append(item)
                selection_chars.clear()
                create_prompt()
            return
        
        if item in remaining:
            item_len = len(item)
            
            # Only add if cursor at end
            if cursor_pos < item_len:
                cursor_pos = item_len
                return
            
            selected.append(item)
            selection_chars.clear()
            remaining.remove(item)
            create_prompt()
            return
        
        for rem in remaining:
            if rem.startswith(item):
                selection_chars = list(rem)
                cursor_pos = len(rem)
                break
    
    def remove_option():
        if not selected:
            return
        
        last = selected.pop()
        if not wildcard or '*' not in last:
            remaining.append(last)
        create_prompt()
        
    try:
        print("\nUse ⬆⬇ Keys to select options. Press Enter when empty to confirm, or Enter to add text. Escape when empty to delete last.")
        # # Draw the prompt
        # sys.stdout.write(new_prompt)
        # sys.stdout.flush()

        # TODO: Optimize
        while True:
            current_text = "".join(selection_chars)

            # Redraw the prompt
            sys.stdout.write("\033[1G" + CLEAR_LINE)
            sys.stdout.write(f"{new_prompt} {current_text}")
            sys.stdout.write(ABS_COLUMN.format(prompt_count + cursor_pos + 1))
            sys.stdout.flush()

            # Read input
            char = get_char_async(timeout=0.05)

            if char is None:
                continue

            if char in ("\r", "\n"):
                if selection_chars:
                    add_option(current_text)
                else:
                    break

            elif char == "\x08":
                # Handle backspace
                if selection_chars:
                    selection_chars.pop()
                    cursor_pos -= 1
                else:
                    remove_option()
                    
            elif char == "DELETE":
                # Handle Delete
                x, y = get_posix_cursor_pos()
                col = x - len(prompt)
                if len(selection_chars) > col:
                    selection_chars.pop(col)
                    select_index = -1

            elif char == "\x03":
                # Handle Ctrl+C
                raise KeyboardInterrupt
            
            elif char in ("UP", "DOWN"):
                if options_count:
                    if select_index == -1:
                        select_index = 0 if char == "UP" else options_count - 1                        
                    elif char == "UP":
                        select_index -= 1
                        if select_index < 0:
                            select_index = options_count - 1
                    else:
                        select_index += 1
                        if select_index >= options_count:
                            select_index = 0
                    selection_chars = list(remaining[select_index])
                    cursor_pos = len(selection_chars)
                
            elif char in ("LEFT", "RIGHT"):
                x, y = get_posix_cursor_pos()
                
                if char == "LEFT":
                    if x > prompt_count:
                        # sys.stdout.write(CURSOR_LEFT.format(1))
                        cursor_pos -= 1
                else:
                    if x < prompt_count + len(current_text):
                        # sys.stdout.write(CURSOR_RIGHT.format(1))
                        cursor_pos += 1
                        
            elif char == "HOME":
                # sys.stdout.write(ABS_COLUMN.format(prompt_count))
                cursor_pos = 0
                
            elif char == "END":
                # sys.stdout.write(ABS_COLUMN.format(prompt_count) + len(current_text))    
                cursor_pos = len(current_text)
                
            elif char and ord(char) >= 32:
                # Append typed character
                selection_chars.append(char)
                select_index = -1
                cursor_pos += 1

    except KeyboardInterrupt:
        sys.stdout.write("\nCancelled.\n")
        sys.stdout.flush()
        raise
    
    if wildcard:
        import fnmatch
        final_list = set()
        for item in selected:
            if '*' in item:
                final_list.update({
                    option
                    for option in options
                    if any(
                        fnmatch.fnmatchcase(option, pattern)
                        for pattern in selected
                    )
                })
            else:
                final_list.add(item)
    print()
    return selected


# TODO: test linux
def prompt_regex(message: str, preview_options: list[str]) -> str:
    if not preview_options:
        sys.stderr.write(f"Prompt regex has no available options!\n")
        return None
    
    if not preview_options or sys.platform != "win32":
        while True:
            pattern = input(message)
            if pattern:
                try:
                    regex = re.compile(pattern)
                except re.error:
                    filtered_options = ["(Invalid Regex...)"]
            else:
                return None
        

    pattern_chars = []

    # ANSI escape sequences
    CLEAR_LINE = "\033[2K"
    CURSOR_UP = "\033[{}A"
    CURSOR_DOWN = "\033[{}B"
    CLEAR_DOWN = "\033[J"

    if os.name == "nt":
        os.system("")

    preview_lines = 0

    try:
        # Draw the prompt
        sys.stdout.write(message)
        sys.stdout.flush()

        # TODO: Optimize
        while True:
            current_pattern = "".join(pattern_chars)

            # Filter preview options
            if current_pattern:
                try:
                    regex = re.compile(current_pattern)
                    filtered_options = [
                        opt for opt in preview_options
                        if regex.search(str(opt))
                    ]
                except re.error:
                    filtered_options = ["(Invalid Regex...)"]
            else:
                filtered_options = preview_options

            # Limit preview size
            term_height = get_terminal_height()
            display_limit = min(10, max(1, term_height - 4))
            visible_options = filtered_options[:display_limit]

            # Clear the previous preview
            if preview_lines:
                sys.stdout.write(CURSOR_DOWN.format(1))
                for _ in range(preview_lines):
                    sys.stdout.write("\r" + CLEAR_LINE)
                    sys.stdout.write(CURSOR_DOWN.format(1))

                # Return to the prompt
                sys.stdout.write(CURSOR_UP.format(preview_lines + 1))

            # Redraw the prompt
            sys.stdout.write("\r" + CLEAR_LINE)
            sys.stdout.write(f"{message}{current_pattern}")

            # Draw the new preview
            remaining = len(filtered_options) - len(visible_options)
            preview_lines = len(visible_options) + (1 if remaining > 0 else 0)

            for option in visible_options:
                sys.stdout.write("\n\r")
                sys.stdout.write(f"  -> {option}")

            if remaining > 0:
                sys.stdout.write("\n\r")
                sys.stdout.write(f"  ... and {remaining} more matches")

            # Return to the input position at the end of the prompt
            if preview_lines:
                sys.stdout.write(CURSOR_UP.format(preview_lines))

            sys.stdout.write(f"\r\033[{len(message) + len(current_pattern)}C")

            sys.stdout.flush()

            # Read input
            char = get_char_async(timeout=0.05)

            if char is None:
                continue

            if char in ("\r", "\n"):
                # Move below the preview and finish
                if preview_lines:
                    sys.stdout.write(CURSOR_DOWN.format(preview_lines))
                sys.stdout.write("\n")
                sys.stdout.flush()
                break

            elif char in ("\x7f", "\x08", "DELETE"):
                # Handle backspace
                if pattern_chars:
                    pattern_chars.pop()

            elif char == "\x03":
                # Handle Ctrl+C
                raise KeyboardInterrupt
            
            elif char in ("LEFT", "RIGHT", "UP", "DOWN", "HOME", "END"):
                continue

            elif char and ord(char) >= 32:
                # Append typed character
                pattern_chars.append(char)

    except KeyboardInterrupt:
        sys.stdout.write("\nCancelled.\n")
        sys.stdout.flush()
        return ""

    return "".join(pattern_chars)

