from dataclasses import dataclass
import os
import sys
import re
import fnmatch
import time
from pathlib import Path
from typing import Literal, Iterable, Callable, Optional, Tuple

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

def prompt_selection(
    label: str,
    prompt: str,
    options: Iterable[str],
    wildcard: bool=False,
    default: str | list[str]=None,
    showOptions: bool=True,
    preview_wildcard: bool = False,
    draw_preview: Callable[[str], str] | None = None,
    resolve_wildcard: bool = True
) -> list[str] | None:
    
    def return_default():
        if isinstance(default, list):
            append_to_line_above(prompt, ", ".join(default))
            return default
        else:
            append_to_line_above(prompt, default)
            return [d.strip() for d in default.split(',')]
    
    if showOptions:
        print(f"\nAvailable {label}:")    
        for option in options:
            
            if isinstance(default, list):
                if option in default:
                    print(f" - *{option}*")            
            elif option == default:
                print(f" - *{option}*")
            else:
                print(f" - {option}")
                
    if sys.platform == "win32":
        selected = input_add_options(prompt, options, wildcard, preview_wildcard=preview_wildcard, draw_preview=draw_preview, resolve_wildcard=resolve_wildcard)
        if not selected:
            if default:
                return return_default()
        return selected
                
    while True:
        # TODO: Test changes to default and return list(matched)
        answer = input(prompt).strip()

        if not answer:
            if default:
                return return_default()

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

        return list(matched)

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

def get_char_async(timeout: float = 0.05) -> Tuple[Optional[str], Optional[str]]:
    """Checks if a key is waiting asynchronously. 
    
    Returns a tuple: (key_name, modifier_name)
    """
    if os.name == 'nt':
        import msvcrt
        import ctypes
        
        # Native Win32 function to check real-time modifier states
        def get_win_modifiers():
            # 0x8000 check determines if the high-order bit is set (key is pressed down)
            is_shift = bool(ctypes.windll.user32.GetKeyState(0x10) & 0x8000)
            is_ctrl = bool(ctypes.windll.user32.GetKeyState(0x11) & 0x8000)
            is_alt = bool(ctypes.windll.user32.GetKeyState(0x12) & 0x8000)
            
            if is_ctrl and is_shift: return "CTRL_SHIFT"
            if is_ctrl: return "CTRL"
            if is_shift: return "SHIFT"
            if is_alt: return "ALT"
            return None

        start = time.time()
        while time.time() - start < timeout:
            if msvcrt.kbhit():
                char = msvcrt.getwch()
                modifier = get_win_modifiers()
                
                # 1. Handle regular arrow/navigation blocks (\x00 or \xe0 prefixes)
                if char in ("\x00", "\xe0"):  
                    next_char = msvcrt.getwch()
                    
                    win_nav = {
                        "I": "PAGE_UP", "Q": "PAGE_DOWN", "G": "HOME", "O": "END", 
                        "S": "DELETE", "H": "UP", "P": "DOWN", "K": "LEFT", "M": "RIGHT"
                    }
                    
                    win_ctrl = {
                        " ": "UP", " ": "DOWN", "s": "LEFT", "t": "RIGHT",
                        " ": "PAGE_UP", "v": "PAGE_DOWN", "w": "HOME", "u": "END"
                    }
                    
                    if next_char in win_ctrl:
                        return (win_ctrl[next_char], "CTRL")
                    if next_char in win_nav:
                        # Fallback if win_modifiers missed it, but scancode caught it
                        final_mod = modifier if modifier else ("SHIFT" if char == "\x00" else None)
                        return (win_nav[next_char], final_mod)
                        
                    return ("", None)
                
                # 2. Layout fix: If 'à' or another char was read but Shift/Ctrl is down, 
                # map it cleanly instead of returning the raw localized character.
                if modifier == "SHIFT" and char == 'à':
                    # If you were pressing Shift + Arrow when 'à' fired, resolve the arrow
                    # Otherwise, return it as a modified text key
                    return (char, "SHIFT") 
                    
                return (char, modifier)
            time.sleep(0.01)
        return None, None
        
    else:
        import tty
        import termios
        import select
        
        if not sys.stdin.isatty():
            return (sys.stdin.read(1), None)
            
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            rlist, _, _ = select.select([sys.stdin], [], [], timeout)
            if rlist:
                char = sys.stdin.read(1)
                if char == '\x1b':
                    r, _, _ = select.select([sys.stdin], [], [], 0.01)
                    if r:
                        next_chars = sys.stdin.read(2)
                        
                        # Standard Arrows
                        if next_chars == '[A': return ("UP", None)
                        if next_chars == '[B': return ("DOWN", None)
                        if next_chars == '[D': return ("LEFT", None)
                        if next_chars == '[C': return ("RIGHT", None)
                        if next_chars == '[F': return ("END", None)
                        if next_chars == '[H': return ("HOME", None)  
                        
                        # Handle Modified Keys (\x1b[1;5A layout)
                        if next_chars == '[1':
                            modifier_sequence = sys.stdin.read(3)  # Reads ';5A'
                            if len(modifier_sequence) == 3 and modifier_sequence[0] == ';':
                                mod = modifier_sequence[1]
                                direction = modifier_sequence[2]
                                
                                # Resolve modifier
                                mod_name = None
                                if mod == '2': mod_name = "SHIFT"
                                elif mod == '3': mod_name = "ALT"
                                elif mod == '5': mod_name = "CTRL"
                                elif mod == '6': mod_name = "CTRL_SHIFT"
                                
                                # Resolve direction
                                dir_name = ""
                                if direction == 'A': dir_name = "UP"
                                elif direction == 'B': dir_name = "DOWN"
                                elif direction == 'C': dir_name = "RIGHT"
                                elif direction == 'D': dir_name = "LEFT"
                                
                                if dir_name:
                                    return (dir_name, mod_name)
                            return ('\x1b' + next_chars + modifier_sequence, None)
                        
                        # Handle 4-character layouts (PageUp, PageDown, Delete)
                        if next_chars in ('[3', '[5', '[6'):
                            extra = sys.stdin.read(1)
                            if extra == '~':
                                if next_chars == '[5': return ("PAGE_UP", None)
                                if next_chars == '[6': return ("PAGE_DOWN", None)
                                if next_chars == '[3': return ("DELETE", None)
                            return ('\x1b' + next_chars + extra, None)
                            
                        return ('\x1b' + next_chars, None) 
                return (char, None)
            return (None, None)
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


# TODO: Char inserting
# TODO: Test on linux and remove fallback
def input_options(prompt: str, options: list[str], default: str | None = None) -> str:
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
    choice_index = -1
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
            char, mod = get_char_async(timeout=0.05)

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
                    choice_index = -1

            elif char == "\x03":
                # Handle Ctrl+C
                raise KeyboardInterrupt
            
            elif char in ("UP", "DOWN"):
                if choice_index == -1:
                    if default:
                        choice_index = options.index(default)
                    else:
                        choice_index = 0 if char == "DOWN" else options_count - 1
                elif char == "UP":
                    choice_index -= 1
                    if choice_index < 0:
                        choice_index = options_count - 1
                else:
                    choice_index += 1
                    if choice_index >= options_count:
                        choice_index = 0
                selection_chars = list(options[choice_index])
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
                choice_index = -1
                cursor_pos += 1

    except KeyboardInterrupt:
        sys.stdout.write("\nCancelled.\n")
        sys.stdout.flush()
        raise
    
    print()
    return "".join(selection_chars)

# TODO: Handle terminal resize
# TODO: Switch to old version if all options fit on 1 line
# TODO: Cleanup and optimize (Very poorly optimized right now)
def input_add_options(
    prompt: str,
    options: list[str],
    wildcard: bool = False,
    delimeter = ', ',
    preview_wildcard: bool = False,
    draw_preview: Callable[[str], str] | None = None,
    resolve_wildcard: bool = True
) -> list[str]:
    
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
    SAVE_CURSOR = "\033[s"
    RESTORE_CURSOR = "\033[u"
    SCROLL_UP = "\033[{}T"
    SCROLL_DOWN = "\033[{}S"
    
    if os.name == "nt":
        os.system("")
        
    # If prompt starts with newline, move to newline before replacing all
    if prompt[0] in ('\r', '\n'): print()        
    prompt = prompt.strip('\r\n').replace('\r', '').replace('\n', ' ')

    def calc_wildselection():
        nonlocal wild_selection, selected
        if not wildcard or not preview_wildcard: return
        
        wild_selection.clear()
        
        wild_items = [item for item in selected if '*' in item]
        
        for item in remaining:
            for wild in wild_items:
                if fnmatch.fnmatch(item, wild):
                    wild_selection.append(item)
                    break
                
        return wild_selection
    
    def is_wildcard_selected() -> bool:
        return wildcard and preview_wildcard and selected and '*' in selected[select_index]
    
    def update_wild_matches():
        nonlocal wild_matches, wild_count, max_wild
        if not is_wildcard_selected(): 
            wild_count = 0
            wild_matches.clear()
            return
        
        wild_matches = [
                item for item in options
                if fnmatch.fnmatch(item, selected[select_index])
            ]
        wild_count = len(wild_matches)
        
    def create_prompt():
        nonlocal prompt_count, options_count, remaining, prompt, cursor_pos, selected #, new_prompt
        # new_prompt = f"{prompt} {delimeter.join(selected)}" 
        # if selected:
        #     new_prompt += ", "
        # prompt_count = len(new_prompt) + 1
        options_count = len(remaining)
        cursor_pos = len(selection_chars)
        calc_wildselection()
        update_wild_matches()
    
    # TODO: Unused
    @dataclass
    class PreviewData:
        draw_start: int
        max_items: int
        count: int        
    
    selection_chars: list = []
    # new_prompt: str
    prompt_count: int = len(prompt) + 1
    options_count: int 
    choice_index: int = -1
    cursor_pos: int = 0
    options = list(options)
    remaining: list[str] = options.copy()
    selected: list[str] = []
    wild_selection: list[str] = []
    wild_matches: list[str] = []
    depth: int = 0
    last_depth: int = 0
    select_index: int = 0
    max_height = get_terminal_height()
    # preview: PreviewData = PreviewData()
    # preview.draw_start = 0
    # preview.max_items = max_height - 4
    # preview.count = len(selected)
    # wild_preview: PreviewData = PreviewData()
    # wild_preview.draw_start = 0
    # wild_preview.count = 0
    # wild_preview.max_items = preview.max_items - 3
    
    max_items = max_height - 4
    draw_start: int = 0
    sel_count = len(selected)
    
    wild_start: int = 0
    wild_count = len(wild_matches)
    max_wild: int = max_items - 7
    
    
    create_prompt()
    
    def clear_line():
        sys.stdout.write("\033[1G" + CLEAR_LINE)
        
    def add_option(item):
        nonlocal selected, selection_chars, cursor_pos, draw_start, max_items, sel_count
        if wildcard and '*' in item:
            # import fnmatch
        
            if any(fnmatch.fnmatch(o, item) for o in options):
                selected.append(item)
                selection_chars.clear()
                sel_count += 1
                
                # Ensure bottom of list visible
                if sel_count > max_items:
                    draw_start = max(sel_count - max_items, 0)
                    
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
            sel_count += 1
            
            # Ensure bottom of list visible
            if sel_count > max_items:
                draw_start = max(sel_count - max_items, 0)
            
            create_prompt()
            return
        
        for rem in remaining:
            if rem.startswith(item):
                selection_chars = list(rem)
                cursor_pos = len(rem)
                break
            
    def remove_option(delete: bool = False):
        nonlocal selected, select_index
        if not selected:
            return
        
        if delete or is_wildcard_selected():
            item = selected[select_index]
            selected = selected[:select_index] + selected[select_index + 1:]            
        else:
            item = selected.pop()
            
        if select_index >= len(selected):
            select_index = max(len(selected) - 1, 0)
            
        if not wildcard or '*' not in item:
            remaining.append(item)

        create_prompt()
        
    def return_to_top(clear: bool = False):
        nonlocal depth
        sys.stdout.flush()
        # if not clear:
        #     height = get_terminal_height()
            
        #     if depth > height:
        #         remaining_lines = depth
        #         while remaining_lines:
        #             inc = min(remaining_lines, height - 1)
        #             sys.stdout.write(CURSOR_UP.format(inc))
        #             sys.stdout.write(SCROLL_UP.format(inc))
        #             remaining_lines -= inc
        #         # TODO: incrementally go up each screen and scroll
        #     else:
        #         sys.stdout.write(CURSOR_UP.format(depth))
        #     depth = 0
        #     return
        
        for i in range(depth): #range(len(selected) + 1):
            sys.stdout.write(CURSOR_UP.format(1))
            depth -= 1
            if clear:
                sys.stdout.write("\033[1G" + CLEAR_LINE)
               
                
    def draw_list():
        nonlocal selected, depth, last_depth, select_index, wild_selection, draw_start, max_height, max_items, sel_count, wild_matches, wild_count, wild_start
        if not selected:
            
            if last_depth:
                for i in range(last_depth):
                    sys.stdout.write('\n')
                    sys.stdout.write("\033[1G" + CLEAR_LINE)
                depth += last_depth
                return_to_top()
            
            return
        
        def write_item(item: str):
            nonlocal depth
            sys.stdout.write('\n')
            sys.stdout.write("\033[1G" + CLEAR_LINE)
            sys.stdout.write(f" - {item}")
            sys.stdout.flush()
            depth += 1
        
        wildcard_selected = is_wildcard_selected()
        
        if wildcard_selected:
            sel_start = max(select_index - 1, 0)
            sel_end = min(select_index + 1, sel_count-1)
            mini_previews = selected[sel_start:sel_end+1]
            mini_sel_index = 1 if select_index else 0
            # wild_item = selected[select_index]
            # write_item(f"[sel] {wild_item}")
            # sys.stdout.write('\n')
            # sys.stdout.write("\033[1G" + CLEAR_LINE)
            # sys.stdout.write("Use PAGE UP/DOWN to")
            for i in range(0, len(mini_previews)):
                sel = mini_previews[i]
                if i == mini_sel_index:
                    write_item(f"[sel] {sel}")
                else:
                    write_item(sel)
            if sel_count > len(mini_previews):
                write_item(f"--- Truncated [{sel_start}-{sel_end}]/{sel_count - 1} --- SHIFT + UP/DOWN ---")
                
            # wild_matches = [
            #         item for item in options
            #         if fnmatch.fnmatch(item, wild_item)
            #     ]
            
            # wild_count = len(wild_matches)
            # max_wild = max_items - 2
            max_start = max(wild_count - max_wild, 0)
            wild_start = min(wild_start, max_start)
            draw_count = min(wild_count, max_wild)
            draw_end = wild_start + draw_count
            
            sys.stdout.write('\n')
            sys.stdout.write("\033[1G" + CLEAR_LINE)
            sys.stdout.write('\n')
            sys.stdout.write("\033[1G" + CLEAR_LINE)
            sys.stdout.write("Wildcard matches:")
            depth += 2
            try:
                for i in range(wild_start, draw_end):
                # for i, sel in enumerate(selected):
                    sel = wild_matches[i]
                    write_item(sel)
                    
                if draw_count < wild_count:
                    write_item(f"--- Truncated [{wild_start}-{draw_end-1}]/{wild_count-1} --- PAGE UP/DOWN ---")
            except Exception as e:
                print(f"Error: {e}")
            
        else:        
            # max_height = get_terminal_height()
            # max_items = max_height - 4
            # sel_count = len(selected)
            max_start = max(sel_count - max_items, 0)
            draw_start = min(draw_start, max_start)
            draw_count = min(sel_count, max_items)
            draw_end = min(sel_count, draw_start + draw_count)
            
            bs_index = sel_count - 1
            can_delete = len(selection_chars) == 0
            
            if draw_start > max_start:
                draw_start = max_start
                                
            if len(selected) == 1:
                sel = selected[0]
                if can_delete:
                    write_item(f"[del/bs] {sel}")
                elif draw_preview:
                    write_item(draw_preview(sel))
                else:
                    write_item(sel)
            else:
                try:
                    for i in range(draw_start, draw_end):
                    # for i, sel in enumerate(selected):
                        sel = selected[i]
                        if can_delete:
                            if i == select_index:
                                if i == bs_index:
                                    write_item(f"[sel/del/bs] {sel}")
                                else:
                                    write_item(f"[sel/del] {sel}")
                            elif i == bs_index:
                                write_item(f"[bs] {sel}")
                            elif draw_preview:
                                write_item(draw_preview(sel))
                            else:
                                write_item(sel)
                        elif i == select_index:
                            write_item(f"[sel] {sel}")
                        elif draw_preview:
                            write_item(draw_preview(sel))
                        else:
                            write_item(sel)
                except Exception as e:
                    print(f"Error: {e}")
            
            
                        
            if draw_count < sel_count:
                write_item(f"--- Truncated [{draw_start}-{draw_end}]/{sel_count} --- PAGE UP/DOWN ---")
                
            
            # write_item(f"[del] {del_item}")
            # for sel in selected[1:-1]:
            #     write_item(sel)
            # write_item(f"[bs] {back_item}")
            
        # if wildcard and preview_wildcard and wild_selection:
        #     sys.stdout.write('\n')
        #     sys.stdout.write("\033[1G" + CLEAR_LINE)
        #     sys.stdout.write('\n')
        #     sys.stdout.write("\033[1G" + CLEAR_LINE)
        #     sys.stdout.write("Wildcard matches:")
        #     depth += 2
        #     for wild in wild_selection:
        #         write_line(wild)
        
        new_depth = depth
        erase_depth = min(last_depth - depth, max_height)
        if erase_depth > 0:
            for i in range(erase_depth):
                sys.stdout.write('\n')
                sys.stdout.write("\033[1G" + CLEAR_LINE)
            depth += erase_depth
        
        last_depth = new_depth
        return_to_top()
        
    try:
        print("\nUse ⬆⬇ Keys to select options, hold SHIFT to select for deletion. Press Enter when empty to confirm, or Enter to add text. Escape when empty to delete last.")
        # # Draw the prompt
        # sys.stdout.write(new_prompt)
        # sys.stdout.flush()
        # sys.stdout.write(SAVE_CURSOR)

        # TODO: Optimize
        while True:
            
            max_height = get_terminal_height()
            max_items = max_height - 5
            sel_count = len(selected)
            max_wild = max_items - 7
            # preview.max_items = max_height - 4
            # preview.count = len(selected)
            
            
            # if sel_count 
            
            # max_start = max(sel_count - max_items, 0)
            # draw_count = min(sel_count, max_items)
            # draw_end = draw_start + draw_count
            
            current_text = "".join(selection_chars)

            # Redraw the prompt
            # sys.stdout.write(RESTORE_CURSOR)
            sys.stdout.write("\033[1G" + CLEAR_LINE)
            # sys.stdout.write(SAVE_CURSOR)
            sys.stdout.write(f"{prompt} {current_text}")
            draw_list()
            # sys.stdout.write(f"{new_prompt} {current_text}")
            sys.stdout.write(ABS_COLUMN.format(prompt_count + cursor_pos + 1))
            sys.stdout.flush()

            # Read input
            char, mod = get_char_async(timeout=0.05)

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
                if len(selection_chars) >= col:
                    selection_chars.pop(col - 1)
                    choice_index = -1
                elif len(selection_chars) == 0:
                    remove_option(delete=True)
                    
            elif char == "PAGE_UP":
                if is_wildcard_selected():
                    if wild_start > 0:
                        wild_start -= 1
                else:
                    if draw_start > 0:
                        draw_start -= 1
                    
            elif char == "PAGE_DOWN":
                if is_wildcard_selected():
                    if wild_start < wild_count - max_wild:
                        wild_start += 1
                else:
                    if draw_start < len(selected) - max_items:
                        draw_start += 1

            elif char == "\x03":
                # Handle Ctrl+C
                raise KeyboardInterrupt
            
            elif char in ("UP", "DOWN"):
                
                if mod == "SHIFT":
                    if char == "UP":
                        if select_index > 0:
                            select_index -= 1
                    else:
                        if select_index < len(selected) - 1:
                            select_index += 1
                    
                    update_wild_matches()
                                            
                elif options_count:
                    if choice_index == -1:
                        choice_index = 0 if char == "DOWN" else options_count - 1                        
                    elif char == "UP":
                        choice_index -= 1
                        if choice_index < 0:
                            choice_index = options_count - 1
                    else:
                        choice_index += 1
                        if choice_index >= options_count:
                            choice_index = 0
                    selection_chars = list(remaining[choice_index])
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
                selection_chars.insert(cursor_pos, char)
                choice_index = -1
                cursor_pos += 1

    except KeyboardInterrupt:
        sys.stdout.write("\nCancelled.\n")
        sys.stdout.flush()
        raise
    
    if wildcard and resolve_wildcard:
        # import fnmatch
        final_list = set()

        for item in selected:
            if '*' in item:
                final_list.update({
                    option
                    for option in options
                    if fnmatch.fnmatch(option, item)
                    # if any(
                    #     fnmatch.fnmatchcase(option, pattern)
                    #     for pattern in selected
                    # )
                })
            else:
                final_list.add(item)
        return final_list
    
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
            char, mod = get_char_async(timeout=0.05)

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

