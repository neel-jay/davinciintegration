#!/usr/bin/env python3
"""
Quick Start Example

This script shows the simplest way to get started with the DaVinci Resolve API.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from davinci_resolve_api import get_resolve_api, ResolveError


def main():
    """Quick start demonstration"""
    
    print("DaVinci Resolve Quick Start\n")
    
    try:
        # Connect to DaVinci Resolve
        api = get_resolve_api()
        print(f"✓ Connected to: {api.resolve.GetProductName()}")
        print(f"  Version: {api.resolve.GetVersionString()}")
        
        # Get current project info
        project = api.project
        print(f"\n✓ Current Project: {project.GetName()}")
        
        # Get current timeline info
        timeline_info = api.get_timeline_info()
        if timeline_info:
            print(f"\n✓ Current Timeline: {timeline_info['name']}")
            print(f"  Duration: {timeline_info['duration']} frames")
            print(f"  Video Tracks: {timeline_info['track_count']['video']}")
            print(f"  Audio Tracks: {timeline_info['track_count']['audio']}")
        else:
            print("\n⚠ No timeline is currently active")
        
        # List available projects
        projects = api.get_project_list()
        print(f"\n✓ Available Projects ({len(projects)}):")
        for proj in projects[:10]:  # Show first 10
            print(f"  - {proj}")
        
        print("\n" + "=" * 50)
        print("You're ready to start editing!")
        print("Try: python davinci_cli.py --interactive")
        print("=" * 50)
        
    except ResolveError as e:
        print(f"✗ Error: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure DaVinci Resolve is running")
        print("2. Enable scripting: Preferences → General → External Scripting Using → Local")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
