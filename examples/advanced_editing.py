#!/usr/bin/env python3
"""
Advanced Editing Example

This script demonstrates more complex video editing workflows including:
- Multi-track editing
- Color grading
- Complex export settings
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from davinci_resolve_api import get_resolve_api, ResolveError, ExportSettings


def create_music_video_workflow():
    """
    Example: Create a music video workflow
    - Import song and footage
    - Sync footage to beat
    - Apply color grade
    - Export in multiple formats
    """
    
    print("=" * 60)
    print("Music Video Workflow Example")
    print("=" * 60)
    
    try:
        api = get_resolve_api()
        
        # 1. Create project
        print("\n1. Creating project...")
        api.create_project("Music Video Project")
        
        # 2. Create timelines for different versions
        print("\n2. Creating timelines...")
        timelines = ["Director's Cut", "Radio Edit", "Social Media Cut"]
        for timeline_name in timelines:
            api.create_timeline(timeline_name)
            print(f"   ✓ Created: {timeline_name}")
        
        # 3. Set to main timeline
        api.set_current_timeline("Director's Cut")
        
        # 4. Import media (paths would be real in actual use)
        print("\n3. Importing media (example paths)...")
        media_files = [
            # "/path/to/song.wav",
            # "/path/to/footage/scene1.mp4",
            # "/path/to/footage/scene2.mp4",
        ]
        
        if media_files:
            imported = api.import_media(media_files)
            print(f"   ✓ Imported {len(imported)} files")
        else:
            print("   ℹ No media files specified (update the script with your paths)")
        
        # 5. Switch to color page
        print("\n4. Setting up color grading...")
        api.switch_page("color")
        print("   ✓ Switched to color page")
        
        # 6. Setup export formats
        print("\n5. Setting up export formats...")
        export_formats = [
            ExportSettings(
                file_name="MusicVideo_Master",
                directory=os.path.expanduser("~/Desktop/Exports"),
                format="mov",
                codec="ProRes422HQ",
                resolution="1920x1080"
            ),
            ExportSettings(
                file_name="MusicVideo_Web",
                directory=os.path.expanduser("~/Desktop/Exports"),
                format="mp4",
                codec="H264",
                resolution="1920x1080"
            ),
            ExportSettings(
                file_name="MusicVideo_Instagram",
                directory=os.path.expanduser("~/Desktop/Exports"),
                format="mp4",
                codec="H264",
                resolution="1080x1080"
            ),
        ]
        
        for settings in export_formats:
            api.add_render_job(settings)
            print(f"   ✓ Added: {settings.file_name}.{settings.format}")
        
        print("\n" + "=" * 60)
        print("Workflow setup complete!")
        print("\nNext steps:")
        print("  1. Add your media files to the timeline")
        print("  2. Edit and sync to the music")
        print("  3. Apply color grading in the Color page")
        print("  4. Go to Deliver page and start rendering")
        print("=" * 60)
        
    except ResolveError as e:
        print(f"\n✗ Error: {e}")


def create_documentary_workflow():
    """
    Example: Create a documentary workflow
    - Multiple interview tracks
    - B-roll management
    - Audio sync
    """
    
    print("\n" + "=" * 60)
    print("Documentary Workflow Example")
    print("=" * 60)
    
    try:
        api = get_resolve_api()
        
        # Create project structure
        api.create_project("Documentary Project")
        
        # Create timelines for organization
        timelines = {
            "Interviews": "All interview footage",
            "B-Roll": "B-roll footage organized",
            "Assembly": "Rough assembly",
            "Fine Cut": "Fine cut edit",
            "Final": "Final edit with color and sound"
        }
        
        print("\nCreating timeline structure:")
        for name, description in timelines.items():
            api.create_timeline(name)
            print(f"  ✓ {name}: {description}")
        
        # Switch to media page for importing
        api.switch_page("media")
        print("\n✓ Switched to Media page - ready for import")
        
        # Example of setting up bins in media pool
        print("\nSuggested Media Pool structure:")
        print("  📁 Interviews")
        print("    📁 Subject A")
        print("    📁 Subject B")
        print("  📁 B-Roll")
        print("    📁 Locations")
        print("    📁 Archival")
        print("  📁 Audio")
        print("    📁 Interviews")
        print("    📁 Music")
        print("    📁 SFX")
        
    except ResolveError as e:
        print(f"\n✗ Error: {e}")


def demonstrate_api_features():
    """Demonstrate various API features"""
    
    print("\n" + "=" * 60)
    print("API Features Demonstration")
    print("=" * 60)
    
    try:
        api = get_resolve_api()
        
        # Get detailed project info
        print("\n1. Project Information:")
        print(f"   Name: {api.project.GetName()}")
        
        # Timeline information
        timeline_info = api.get_timeline_info()
        if timeline_info:
            print("\n2. Timeline Information:")
            for key, value in timeline_info.items():
                print(f"   {key}: {value}")
        
        # List clips on track
        print("\n3. Clips on Video Track 1:")
        clips = api.get_clips_on_track("video", 1)
        if clips:
            for i, clip in enumerate(clips, 1):
                print(f"   {i}. {clip.GetName()}")
        else:
            print("   (No clips on track 1)")
        
        # Current page
        print("\n4. Current Page:")
        print(f"   Currently in: {api.resolve.GetCurrentPage()}")
        
    except ResolveError as e:
        print(f"\n✗ Error: {e}")


if __name__ == "__main__":
    print("DaVinci Resolve - Advanced Editing Examples\n")
    
    # Run examples
    create_music_video_workflow()
    create_documentary_workflow()
    demonstrate_api_features()
    
    print("\n" + "=" * 60)
    print("All examples completed!")
    print("=" * 60)
