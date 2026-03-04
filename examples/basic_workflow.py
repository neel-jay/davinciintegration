#!/usr/bin/env python3
"""
Basic Workflow Example

This script demonstrates a complete video editing workflow using
natural language commands parsed and executed through the DaVinci Resolve API.
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from davinci_resolve_api import get_resolve_api, ResolveError
from natural_language_parser import NaturalLanguageParser


def run_workflow():
    """Run a basic video editing workflow"""
    
    print("=" * 60)
    print("DaVinci Resolve + Kimi - Basic Workflow Example")
    print("=" * 60)
    
    # Initialize the parser and API
    parser = NaturalLanguageParser()
    
    try:
        api = get_resolve_api()
        print(f"\n✓ Connected to {api.resolve.GetProductName()}")
    except ResolveError as e:
        print(f"\n✗ Error: {e}")
        print("\nMake sure DaVinci Resolve is running and scripting is enabled:")
        print("  Preferences → General → External Scripting Using → Local")
        return
    
    # Example workflow commands
    workflow_commands = [
        "Create a new project called 'Demo Project'",
        "Create a timeline called 'Main Edit'",
        "Import /path/to/your/video.mp4",
        "Add the video to track 1",
        "Cut the clip at 10 seconds",
        "Switch to the color page",
        "Export as 1080p mp4 to Desktop",
    ]
    
    print("\nWorkflow Steps:")
    print("-" * 60)
    
    for i, command in enumerate(workflow_commands, 1):
        print(f"\n{i}. Command: \"{command}\"")
        
        # Parse the command
        parsed = parser.parse(command)
        print(f"   Parsed as: {parsed.command_type.value}")
        print(f"   Parameters: {parsed.parameters}")
        
        # Here you would execute the command
        # For this example, we just show the parsing
        print(f"   [Would execute: {parsed.command_type.value}]")
    
    print("\n" + "=" * 60)
    print("Workflow demonstration complete!")
    print("=" * 60)


def example_natural_language_batch():
    """Example of processing multiple commands at once"""
    
    parser = NaturalLanguageParser()
    
    complex_command = """
    Create a new project called Travel Video then 
    create a timeline called Main Edit and 
    import video1.mp4, video2.mp4 to the media pool.
    Add video1 to track 1, then cut at 5 seconds.
    Export as 1080p mp4 to Desktop.
    """
    
    print("\nBatch Processing Example:")
    print("-" * 60)
    print(f"Input:\n{complex_command}\n")
    
    commands = parser.parse_batch(complex_command)
    
    print("Parsed Commands:")
    for i, cmd in enumerate(commands, 1):
        print(f"  {i}. {cmd.command_type.value} - {cmd.parameters}")


if __name__ == "__main__":
    run_workflow()
    example_natural_language_batch()
