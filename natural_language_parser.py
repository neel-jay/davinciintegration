"""
Natural Language to DaVinci Resolve Commands Parser

This module parses natural language commands and converts them to 
structured API calls for the DaVinci Resolve integration.
"""

import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

try:  # GPT Astra 6.3 integration is optional; parser works without it.
    from astra_client import AstraError
except Exception:  # pragma: no cover
    class AstraError(RuntimeError):  # type: ignore
        pass

logger = logging.getLogger(__name__)


class CommandType(Enum):
    """Types of supported commands"""
    CREATE_PROJECT = "create_project"
    LOAD_PROJECT = "load_project"
    CREATE_TIMELINE = "create_timeline"
    IMPORT_MEDIA = "import_media"
    ADD_CLIP = "add_clip"
    CUT_CLIP = "cut_clip"
    TRIM_CLIP = "trim_clip"
    SPLIT_CLIP = "split_clip"
    MOVE_CLIP = "move_clip"
    DELETE_CLIP = "delete_clip"
    APPLY_COLOR = "apply_color"
    ADD_TRANSITION = "add_transition"
    EXPORT = "export"
    SWITCH_PAGE = "switch_page"
    UNKNOWN = "unknown"


@dataclass
class ParsedCommand:
    """Represents a parsed command with parameters"""
    command_type: CommandType
    parameters: Dict[str, Any]
    confidence: float
    raw_text: str


class NaturalLanguageParser:
    """
    Parser for natural language video editing commands
    
    Example commands:
    - "Create a new project called My Video"
    - "Import video.mp4 and add it to the timeline"
    - "Cut the clip at 5 seconds"
    - "Export as 1080p mp4 to Desktop"
    """
    
    def __init__(self, astra_client=None):
        self.patterns = self._compile_patterns()
        # Optional GPT Astra 6.3 client, used only when no regex matches.
        self.astra_client = astra_client
    
    def _compile_patterns(self) -> Dict[CommandType, List[re.Pattern]]:
        """Compile regex patterns for command matching"""
        return {
            CommandType.CREATE_PROJECT: [
                re.compile(r"create (?:a )?(?:new )?project(?: called| named)?\s+(.+?)$", re.I),
                re.compile(r"new project(?: called| named)?\s+(.+?)$", re.I),
                re.compile(r"start (?:a )?new project(?: called| named)?\s+(.+?)$", re.I),
            ],
            CommandType.LOAD_PROJECT: [
                re.compile(r"open project\s+(.+?)$", re.I),
                re.compile(r"load project\s+(.+?)$", re.I),
                re.compile(r"switch to project\s+(.+?)$", re.I),
            ],
            CommandType.CREATE_TIMELINE: [
                re.compile(r"create (?:a )?(?:new )?timeline(?: called| named)?\s+(.+?)$", re.I),
                re.compile(r"new timeline(?: called| named)?\s+(.+?)$", re.I),
                re.compile(r"add (?:a )?timeline(?: called| named)?\s+(.+?)$", re.I),
            ],
            CommandType.IMPORT_MEDIA: [
                re.compile(r"import\s+(.+)$", re.I),
                re.compile(r"bring in\s+(.+)$", re.I),
            ],
            CommandType.ADD_CLIP: [
                re.compile(r"add\s+(.+?)\s+to (?:the )?(?:timeline|track\s+\d+)", re.I),
                re.compile(r"place\s+(.+?)\s+on (?:the )?timeline", re.I),
                re.compile(r"put\s+(.+?)\s+(?:on|in)(?: the)? timeline", re.I),
                re.compile(r"add (?:media|file|video|clip)(?: the)?\s+(.+?)(?:\s+to\s+(?:the )?(?:timeline|track\s+\d+))?$", re.I),
            ],
            CommandType.CUT_CLIP: [
                re.compile(r"cut(?: the)? clip(?: at)?\s+(.+?)$", re.I),
                re.compile(r"split(?: the)? clip(?: at)?\s+(.+?)$", re.I),
                re.compile(r"split(?:\s+at)?\s+(.+?)$", re.I),
                re.compile(r"razor(?: at)?\s+(.+?)$", re.I),
            ],
            CommandType.TRIM_CLIP: [
                re.compile(r"trim (?:the )?clip\s+(?:to )?(.+?)$", re.I),
                re.compile(r"shorten (?:the )?clip\s+(?:to )?(.+?)$", re.I),
                re.compile(r"(?:trim|cut) (?:off )?(?:the )?(beginning|start|end)(?:\s+by)?\s+(.+?)$", re.I),
            ],
            CommandType.DELETE_CLIP: [
                re.compile(r"delete(?: the)? clip(?: at)?\s+(.+?)$", re.I),
                re.compile(r"remove(?: the)? clip(?: at)?\s+(.+?)$", re.I),
            ],
            CommandType.APPLY_COLOR: [
                re.compile(r"apply (?:color )?grade(?: to)?\s+(.+?)$", re.I),
                re.compile(r"color grade(?: the)?\s+(.+?)$", re.I),
                re.compile(r"make (?:it )?warmer", re.I),
                re.compile(r"make (?:it )?cooler", re.I),
                re.compile(r"increase (?:the )?saturation", re.I),
                re.compile(r"decrease (?:the )?saturation", re.I),
                re.compile(r"adjust (?:the )?brightness", re.I),
            ],
            CommandType.EXPORT: [
                re.compile(r"export(?: the)?(?: timeline| video| project)?(?: as| to)?\s+(.+?)$", re.I),
                re.compile(r"render(?: the)?(?: timeline| video| project)?(?: as| to)?\s+(.+?)$", re.I),
                re.compile(r"save(?: the)? video(?: as| to)?\s+(.+?)$", re.I),
                re.compile(r"export as\s+(.+?)$", re.I),
            ],
            CommandType.SWITCH_PAGE: [
                re.compile(r"switch to (?:the )?(edit|color|fusion|fairlight|deliver|media) page", re.I),
                re.compile(r"go to (?:the )?(edit|color|fusion|fairlight|deliver|media) page", re.I),
                re.compile(r"open (?:the )?(edit|color|fusion|fairlight|deliver|media) page", re.I),
            ],
        }
    
    def parse(self, text: str) -> ParsedCommand:
        """
        Parse a natural language command
        
        Args:
            text: The natural language command
            
        Returns:
            ParsedCommand with extracted parameters
        """
        text = text.strip()
        
        # Try each command pattern
        for cmd_type, patterns in self.patterns.items():
            for pattern in patterns:
                match = pattern.search(text)
                if match:
                    params = self._extract_parameters(cmd_type, match, text)
                    confidence = self._calculate_confidence(cmd_type, match, text)
                    return ParsedCommand(
                        command_type=cmd_type,
                        parameters=params,
                        confidence=confidence,
                        raw_text=text
                    )
        
        # No regex match — fall back to GPT Astra 6.3 when configured.
        if self.astra_client is not None:
            try:
                result = self.astra_client.parse_command(text)
                cmd_type = CommandType(result["command_type"])
                if cmd_type is not CommandType.UNKNOWN:
                    logger.info("Parsed via GPT Astra 6.3: %s", cmd_type.value)
                    return ParsedCommand(
                        command_type=cmd_type,
                        parameters=result.get("parameters") or {},
                        confidence=0.85,
                        raw_text=text,
                    )
            except (AstraError, ValueError, KeyError) as e:
                logger.warning("GPT Astra 6.3 fallback failed, returning UNKNOWN: %s", e)

        # No match found
        return ParsedCommand(
            command_type=CommandType.UNKNOWN,
            parameters={},
            confidence=0.0,
            raw_text=text
        )
    
    def _extract_parameters(self, cmd_type: CommandType, match: re.Match, text: str) -> Dict[str, Any]:
        """Extract parameters based on command type"""
        params = {}
        groups = match.groups()
        
        if cmd_type == CommandType.CREATE_PROJECT:
            params["name"] = groups[0].strip() if groups else "New Project"
        
        elif cmd_type == CommandType.LOAD_PROJECT:
            params["name"] = groups[0].strip() if groups else ""
        
        elif cmd_type == CommandType.CREATE_TIMELINE:
            params["name"] = groups[0].strip() if groups else "Timeline 1"
        
        elif cmd_type == CommandType.IMPORT_MEDIA:
            path = groups[0].strip() if groups else ""
            # Strip a trailing destination phrase, e.g. "to the media pool".
            path = re.sub(r"\s+(?:to|into|in)(?:\s+the)?(?:\s+(?:media pool|project))?\s*$", "", path, flags=re.I)
            params["file_paths"] = [p.strip().strip("'\"") for p in path.split(",") if p.strip()]
        
        elif cmd_type == CommandType.ADD_CLIP:
            params["clip_name"] = groups[0].strip() if groups else ""
            # Try to extract track number
            track_match = re.search(r"track (\d+)", text, re.I)
            if track_match:
                params["track"] = int(track_match.group(1))
        
        elif cmd_type == CommandType.CUT_CLIP:
            time_str = groups[0].strip() if groups else ""
            params["time"] = self._parse_time(time_str)
            params["frame"] = self._time_to_frame(params["time"])
        
        elif cmd_type == CommandType.EXPORT:
            # Extract various export parameters
            settings = groups[0].strip() if groups else ""
            params.update(self._parse_export_settings(settings))
            # Also check for path in the full text
            path_match = re.search(r"\bto\s+(?:the\s+)?([^\s]+?\.(?:mp4|mov|avi|mkv))\b", text, re.I) or re.search(r"to (?:the )?(desktop|documents|downloads|folder)?", text, re.I)
            if path_match:
                target = path_match.group(1) if path_match.groups() and path_match.group(1) else "~/Desktop"
                params["directory"] = self._parse_path(target)
        
        elif cmd_type == CommandType.SWITCH_PAGE:
            params["page"] = groups[0].lower() if groups else "edit"
        
        elif cmd_type == CommandType.APPLY_COLOR:
            if "warmer" in text.lower():
                params["temperature"] = "warm"
            elif "cooler" in text.lower():
                params["temperature"] = "cool"
            elif "saturation" in text.lower():
                params["adjustment"] = "saturation"
                params["direction"] = "increase" if "increase" in text.lower() else "decrease"
        
        return params
    
    def _parse_time(self, time_str: str) -> Dict[str, float]:
        """Parse time string like '5 seconds', '1:30', '00:00:05:12'"""
        result = {"seconds": 0, "frames": 0, "timecode": None}
        
        # Timecode format (HH:MM:SS:FF)
        timecode_match = re.match(r"(\d{1,2}):(\d{2}):(\d{2}):(\d{2})", time_str)
        if timecode_match:
            hours, minutes, seconds, frames = (int(g) for g in timecode_match.groups())
            result["timecode"] = time_str
            result["seconds"] = float(hours * 3600 + minutes * 60 + seconds)
            result["frames"] = frames
            return result
        
        # Minutes:seconds format (M:SS or MM:SS)
        ms_match = re.match(r"(\d+):(\d{2})", time_str)
        if ms_match:
            result["seconds"] = int(ms_match.group(1)) * 60 + int(ms_match.group(2))
            return result
        
        # Seconds only
        sec_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:sec|second)s?", time_str, re.I)
        if sec_match:
            result["seconds"] = float(sec_match.group(1))
            return result
        
        # Frames: "120 frames" or "frame 120"
        frame_match = re.search(r"(\d+)\s*(?:frames?|frm)|\b(?:frames?|frm)\s+(\d+)", time_str, re.I)
        if frame_match:
            result["frames"] = int(frame_match.group(1) or frame_match.group(2))
            return result
        
        # Just a number - assume seconds
        num_match = re.match(r"(\d+(?:\.\d+)?)$", time_str.strip())
        if num_match:
            result["seconds"] = float(num_match.group(1))
        
        return result
    
    def _time_to_frame(self, time_dict: Dict[str, float], fps: float = 24.0) -> int:
        """Convert time dict to frame number"""
        frames = time_dict.get("frames", 0)
        seconds = time_dict.get("seconds", 0)
        return int(frames + seconds * fps)
    
    def _parse_export_settings(self, settings_str: str) -> Dict[str, Any]:
        """Parse export settings from string"""
        params = {}
        
        # Resolution: explicit WxH, or a known preset label (avoid matching
        # arbitrary numbers such as years or parts of file names).
        res_match = re.search(r"\b(\d{3,4})\s*x\s*(\d{3,4})\b", settings_str, re.I)
        if res_match:
            params["resolution"] = f"{res_match.group(1)}x{res_match.group(2)}"
        else:
            presets = {
                "720p": "1280x720", "1080p": "1920x1080", "1440p": "2560x1440",
                "2160p": "3840x2160", "4k": "3840x2160", "8k": "7680x4320",
                "480p": "854x480", "360p": "640x360",
            }
            for label, res in presets.items():
                if re.search(rf"\b{label}\b", settings_str, re.I):
                    params["resolution"] = res
                    break
        
        # Format
        format_match = re.search(r"\.(mp4|mov|avi|mkv|prores|dnxhd)", settings_str, re.I)
        if format_match:
            params["format"] = format_match.group(1).lower()
        else:
            # Check for format mentioned without dot
            for fmt in ["mp4", "mov", "avi", "mkv", "prores"]:
                if fmt in settings_str.lower():
                    params["format"] = fmt
                    break
        
        # Quality/Preset
        quality_match = re.search(r"(high|medium|low|best|draft) quality", settings_str, re.I)
        if quality_match:
            params["quality"] = quality_match.group(1).lower()
        
        return params
    
    def _parse_path(self, path_str: str) -> str:
        """Expand path shortcuts like 'Desktop', 'Documents'"""
        import os
        
        path_str = path_str.strip().strip("'\"")
        
        # Real paths (contain a separator): expand ~ and, for media files,
        # return the containing directory rather than the file itself.
        if "/" in path_str or "\\" in path_str:
            expanded = os.path.expanduser(path_str)
            if re.search(r"\.(mp4|mov|avi|mkv)$", expanded, re.I):
                return os.path.dirname(expanded) or "."
            return expanded

        # Expand home directory
        if path_str.startswith("~"):
            path_str = os.path.expanduser(path_str)

        # Handle common shortcuts
        shortcuts = {
            "desktop": os.path.expanduser("~/Desktop"),
            "documents": os.path.expanduser("~/Documents"),
            "downloads": os.path.expanduser("~/Downloads"),
        }
        
        lower_path = path_str.lower()
        for shortcut, full_path in shortcuts.items():
            if shortcut in lower_path:
                return full_path
        
        return path_str
    
    def _calculate_confidence(self, cmd_type: CommandType, match: re.Match, text: str) -> float:
        """Calculate confidence score for the match"""
        base_confidence = 0.7
        
        # Boost confidence for exact matches
        matched_text = match.group(0)
        coverage = len(matched_text) / len(text)
        base_confidence += coverage * 0.2
        
        # Boost for keyword presence
        keywords = {
            CommandType.CREATE_PROJECT: ["project", "create", "new"],
            CommandType.IMPORT_MEDIA: ["import", "add", "media", "video", "file"],
            CommandType.EXPORT: ["export", "render", "save", "output"],
            CommandType.CUT_CLIP: ["cut", "split", "razor"],
        }
        
        if cmd_type in keywords:
            keyword_matches = sum(1 for kw in keywords[cmd_type] if kw in text.lower())
            base_confidence += min(keyword_matches * 0.05, 0.1)
        
        return min(base_confidence, 1.0)
    
    def parse_batch(self, text: str) -> List[ParsedCommand]:
        """
        Parse multiple commands from text (separated by 'then', 'and', or newlines)
        
        Args:
            text: Multi-command text
            
        Returns:
            List of ParsedCommand objects
        """
        # Split by common separators. Bare "and" is deliberately NOT a
        # separator: it appears inside names ("Rock and Roll") and paths.
        separators = r'(?:\s+and then\s+|\s+then\s+|\s+after that\s+|;|\n|\s+next\s*,\s*)'
        parts = re.split(separators, text, flags=re.I)
        
        commands = []
        for part in parts:
            part = part.strip()
            if part:
                cmd = self.parse(part)
                if cmd.command_type != CommandType.UNKNOWN:
                    commands.append(cmd)
        
        return commands


# Example usage and testing
if __name__ == "__main__":
    parser = NaturalLanguageParser()
    
    test_commands = [
        "Create a new project called My Vacation Video",
        "Import /path/to/video.mp4",
        "Add the video to track 1",
        "Cut the clip at 5 seconds",
        "Export as 1080p mp4 to Desktop",
        "Switch to the color page",
        "Create a timeline called Main Edit",
        "Make it warmer",
        "Render the project as high quality mov",
    ]
    
    print("Natural Language Parser Test:\n")
    for cmd in test_commands:
        result = parser.parse(cmd)
        print(f"Input: {cmd}")
        print(f"  Type: {result.command_type.value}")
        print(f"  Params: {result.parameters}")
        print(f"  Confidence: {result.confidence:.2f}\n")
