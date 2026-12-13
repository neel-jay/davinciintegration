#!/usr/bin/env python3
"""
DaVinci Resolve CLI Tool

A command-line interface for controlling DaVinci Resolve via natural language.
Can be used standalone or as a bridge to Kimi CLI.

Usage:
    python davinci_cli.py "create a new project called My Video"
    python davinci_cli.py "import /path/to/video.mp4"
    python davinci_cli.py --interactive
"""

import argparse
import sys
import os
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from davinci_resolve_api import get_resolve_api, reset_resolve_api, ResolveError
from natural_language_parser import NaturalLanguageParser, CommandType
from astra_client import AstraClient, AstraConfig, MODEL_LABEL


def _make_astra_client(use_astra: bool):
    """Build a GPT Astra 6.3 client when requested via flag/env and configured."""
    env_on = os.environ.get("DAVINCI_USE_ASTRA", "").lower() in ("1", "true", "yes")
    if not (use_astra or env_on):
        return None
    client = AstraClient()
    if not client.config.enabled:
        print(f"⚠ {MODEL_LABEL} requested but ASTRA_API_KEY is not set — using regex parser only")
        return None
    print(f"✓ {MODEL_LABEL} enabled (model: {client.model})")
    return client


class DaVinciCLI:
    """Command-line interface for DaVinci Resolve"""

    def __init__(self, use_astra: bool = False):
        self.parser = NaturalLanguageParser(astra_client=_make_astra_client(use_astra))
        self.api = None
        self.connect()
    
    def connect(self):
        """Connect to DaVinci Resolve"""
        try:
            self.api = get_resolve_api()
            print(f"✓ Connected to {self.api.resolve.GetProductName()}")
            return True
        except ResolveError as e:
            print(f"✗ Error: {e}")
            print("\nMake sure DaVinci Resolve is running and:")
            print("  1. Preferences → General → External Scripting Using → Local")
            return False
    
    def execute_command(self, text: str, dry_run: bool = False) -> bool:
        """
        Execute a natural language command
        
        Args:
            text: Natural language command
            dry_run: If True, only show what would be executed
            
        Returns:
            True if successful
        """
        # Parse the command
        parsed = self.parser.parse(text)
        
        if parsed.command_type == CommandType.UNKNOWN:
            print(f"✗ Could not understand command: \"{text}\"")
            return False
        
        print(f"Parsed: {parsed.command_type.value}")
        print(f"Parameters: {parsed.parameters}")
        print(f"Confidence: {parsed.confidence:.2%}")
        
        if dry_run:
            print(f"[Dry Run] Would execute: {parsed.command_type.value}")
            return True
        
        # Execute based on command type
        return self._execute_parsed(parsed)
    
    def _execute_parsed(self, parsed) -> bool:
        """Execute a parsed command"""
        cmd_type = parsed.command_type
        params = parsed.parameters
        
        try:
            if cmd_type == CommandType.CREATE_PROJECT:
                return self.api.create_project(params.get("name", "New Project"))
            
            elif cmd_type == CommandType.LOAD_PROJECT:
                return self.api.load_project(params.get("name", ""))
            
            elif cmd_type == CommandType.CREATE_TIMELINE:
                return self.api.create_timeline(params.get("name", "Timeline 1"))
            
            elif cmd_type == CommandType.IMPORT_MEDIA:
                file_paths = params.get("file_paths", [])
                if not file_paths:
                    print("✗ No file paths specified")
                    return False
                imported = self.api.import_media(file_paths)
                print(f"✓ Imported {len(imported)} file(s)")
                return len(imported) > 0
            
            elif cmd_type == CommandType.CUT_CLIP:
                frame = params.get("frame")
                if frame:
                    return self.api.razor_at_frame(frame)
                else:
                    return self.api.split_clip_at_playhead()
            
            elif cmd_type == CommandType.SWITCH_PAGE:
                return self.api.switch_page(params.get("page", "edit"))
            
            elif cmd_type == CommandType.EXPORT:
                from davinci_resolve_api import ExportSettings
                settings = ExportSettings(
                    file_name=params.get("file_name", "export"),
                    directory=params.get("directory", os.path.expanduser("~/Desktop")),
                    format=params.get("format", "mp4"),
                    resolution=params.get("resolution", "1920x1080"),
                    codec=params.get("codec", "H264")
                )
                return self.api.add_render_job(settings)
            
            else:
                print(f"⚠ Command type '{cmd_type.value}' not yet implemented")
                return False
                
        except Exception as e:
            print(f"✗ Error executing command: {e}")
            return False
    
    def interactive_mode(self):
        """Run in interactive mode"""
        print("\n" + "=" * 60)
        print("DaVinci Resolve CLI - Interactive Mode")
        print("=" * 60)
        print("Type 'quit' or 'exit' to quit")
        print("Type 'help' for examples")
        print("-" * 60)
        
        while True:
            try:
                text = input("\n> ").strip()
                
                if text.lower() in ['quit', 'exit', 'q']:
                    print("Goodbye!")
                    break
                
                if text.lower() == 'help':
                    self._print_help()
                    continue
                
                if not text:
                    continue
                
                self.execute_command(text)
                
            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except EOFError:
                break
    
    def _print_help(self):
        """Print help information"""
        print("""
Example Commands:
  Project & Timeline:
    - "create a new project called My Video"
    - "load project My Video"
    - "create a timeline called Main Edit"
  
  Media:
    - "import /path/to/video.mp4"
    - "import video1.mp4, video2.mp4"
    - "add video.mp4 to the timeline"
  
  Editing:
    - "cut the clip at 5 seconds"
    - "split at frame 120"
    - "razor at 1:30"
  
  Navigation:
    - "switch to the edit page"
    - "go to the color page"
    - "open the deliver page"
  
  Export:
    - "export as 1080p mp4"
    - "render the timeline to Desktop"
    - "export as high quality mov"
        """)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="DaVinci Resolve CLI - Natural Language Video Editing"
    )
    parser.add_argument(
        "command", 
        nargs="?",
        help="Natural language command to execute"
    )
    parser.add_argument(
        "-i", "--interactive",
        action="store_true",
        help="Run in interactive mode"
    )
    parser.add_argument(
        "-d", "--dry-run",
        action="store_true",
        help="Show what would be executed without doing it"
    )
    parser.add_argument(
        "--batch",
        help="Execute multiple commands from a file"
    )
    parser.add_argument(
        "--astra",
        action="store_true",
        help=f"Use {MODEL_LABEL} as a fallback parser for commands the regex parser misses (needs ASTRA_API_KEY)"
    )

    args = parser.parse_args()

    # Initialize CLI
    cli = DaVinciCLI(use_astra=args.astra)
    
    if not cli.api:
        sys.exit(1)
    
    # Interactive mode
    if args.interactive:
        cli.interactive_mode()
        return
    
    # Batch mode
    if args.batch:
        if not os.path.exists(args.batch):
            print(f"✗ File not found: {args.batch}")
            sys.exit(1)
        
        with open(args.batch, 'r') as f:
            commands = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        
        print(f"Executing {len(commands)} commands from {args.batch}")
        for cmd in commands:
            print(f"\n> {cmd}")
            cli.execute_command(cmd, dry_run=args.dry_run)
        return
    
    # Single command
    if args.command:
        success = cli.execute_command(args.command, dry_run=args.dry_run)
        sys.exit(0 if success else 1)
    else:
        # No command given, show help
        parser.print_help()
        print("\nRun with --interactive for an interactive session")


if __name__ == "__main__":
    main()
