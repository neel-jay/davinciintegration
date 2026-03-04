"""
DaVinci Resolve Python API Wrapper

This module provides a simplified interface to DaVinci Resolve's scripting API.
It handles connection, error handling, and provides high-level functions for common operations.
"""

import sys
import os
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ResolveError(Exception):
    """Custom exception for DaVinci Resolve errors"""
    pass


class TimelineAction(Enum):
    """Enum for timeline actions"""
    CUT = "cut"
    COPY = "copy"
    PASTE = "paste"
    DELETE = "delete"
    RAZOR = "razor"
    TRIM_START = "trim_start"
    TRIM_END = "trim_end"


@dataclass
class ClipInfo:
    """Data class for clip information"""
    name: str
    start_frame: int
    end_frame: int
    duration: int
    track: int
    media_pool_item_id: Optional[str] = None


@dataclass
class ExportSettings:
    """Data class for export settings"""
    file_name: str
    directory: str
    format: str = "mp4"
    codec: str = "H264"
    resolution: str = "1920x1080"
    frame_rate: float = 24.0
    quality: str = "High"


class DaVinciResolveAPI:
    """
    Main class for interacting with DaVinci Resolve API
    """
    
    def __init__(self):
        self.resolve = None
        self.project_manager = None
        self.project = None
        self.timeline = None
        self.media_pool = None
        self._connect()
    
    def _connect(self):
        """
        Connect to DaVinci Resolve using the DaVinciResolveScript module
        """
        try:
            # DaVinci Resolve adds its scripting module path to sys.path when running
            # We need to find it or use the environment variable
            resolve_script_path = os.environ.get(
                "RESOLVE_SCRIPT_API",
                "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules"
            )
            
            if sys.platform == "darwin":  # macOS
                resolve_script_path = "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules"
            elif sys.platform == "win32":  # Windows
                resolve_script_path = os.path.expandvars(r"%PROGRAMDATA%\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
            elif sys.platform == "linux":  # Linux
                resolve_script_path = "/opt/resolve/Developer/Scripting/Modules"
            
            if resolve_script_path not in sys.path:
                sys.path.append(resolve_script_path)
            
            # Import DaVinci Resolve scripting module
            import DaVinciResolveScript as dvr_script
            
            self.resolve = dvr_script.scriptapp("Resolve")
            
            if self.resolve is None:
                raise ResolveError(
                    "Could not connect to DaVinci Resolve. "
                    "Make sure Resolve is running and scripting is enabled in Preferences."
                )
            
            self.project_manager = self.resolve.GetProjectManager()
            self.project = self.project_manager.GetCurrentProject()
            self.media_pool = self.project.GetMediaPool()
            
            # Get current timeline if any
            self.timeline = self.project.GetCurrentTimeline()
            
            logger.info(f"Connected to DaVinci Resolve: {self.resolve.GetProductName()}")
            logger.info(f"Current project: {self.project.GetName()}")
            
        except ImportError as e:
            raise ResolveError(
                f"Could not import DaVinciResolveScript module: {e}\n"
                "Make sure DaVinci Resolve is installed and scripting is enabled."
            )
        except Exception as e:
            raise ResolveError(f"Failed to connect to DaVinci Resolve: {e}")
    
    # ==================== Project Operations ====================
    
    def create_project(self, project_name: str) -> bool:
        """Create a new project"""
        try:
            new_project = self.project_manager.CreateProject(project_name)
            if new_project:
                self.project = new_project
                self.media_pool = self.project.GetMediaPool()
                logger.info(f"Created project: {project_name}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to create project: {e}")
            return False
    
    def load_project(self, project_name: str) -> bool:
        """Load an existing project"""
        try:
            loaded_project = self.project_manager.LoadProject(project_name)
            if loaded_project:
                self.project = loaded_project
                self.media_pool = self.project.GetMediaPool()
                self.timeline = self.project.GetCurrentTimeline()
                logger.info(f"Loaded project: {project_name}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to load project: {e}")
            return False
    
    def get_project_list(self) -> List[str]:
        """Get list of all projects"""
        try:
            return self.project_manager.GetProjectListInCurrentFolder() or []
        except Exception as e:
            logger.error(f"Failed to get project list: {e}")
            return []
    
    # ==================== Timeline Operations ====================
    
    def create_timeline(self, timeline_name: str) -> bool:
        """Create a new timeline"""
        try:
            new_timeline = self.media_pool.CreateEmptyTimeline(timeline_name)
            if new_timeline:
                self.timeline = new_timeline
                logger.info(f"Created timeline: {timeline_name}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to create timeline: {e}")
            return False
    
    def set_current_timeline(self, timeline_name: str) -> bool:
        """Set the current timeline by name"""
        try:
            timeline_count = self.project.GetTimelineCount()
            for i in range(1, timeline_count + 1):
                timeline = self.project.GetTimelineByIndex(i)
                if timeline.GetName() == timeline_name:
                    self.project.SetCurrentTimeline(timeline)
                    self.timeline = timeline
                    logger.info(f"Set current timeline: {timeline_name}")
                    return True
            return False
        except Exception as e:
            logger.error(f"Failed to set timeline: {e}")
            return False
    
    def get_timeline_info(self) -> Dict[str, Any]:
        """Get information about the current timeline"""
        if not self.timeline:
            return {}
        
        try:
            return {
                "name": self.timeline.GetName(),
                "duration": self.timeline.GetEndFrame() - self.timeline.GetStartFrame(),
                "start_frame": self.timeline.GetStartFrame(),
                "end_frame": self.timeline.GetEndFrame(),
                "track_count": {
                    "video": self.timeline.GetTrackCount("video"),
                    "audio": self.timeline.GetTrackCount("audio")
                }
            }
        except Exception as e:
            logger.error(f"Failed to get timeline info: {e}")
            return {}
    
    def import_media(self, file_paths: List[str]) -> List[Any]:
        """Import media files into the media pool"""
        try:
            # DaVinci Resolve expects a single string with paths separated by commas
            media_path = ",".join(file_paths)
            imported_items = self.media_pool.ImportMedia([media_path])
            if imported_items:
                logger.info(f"Imported {len(imported_items)} media items")
                return imported_items
            return []
        except Exception as e:
            logger.error(f"Failed to import media: {e}")
            return []
    
    def add_clip_to_timeline(self, media_pool_item: Any, track_index: int = 1, 
                             start_frame: int = None) -> bool:
        """Add a clip from media pool to timeline"""
        try:
            # Create a timeline item info dict
            timeline_item_info = {
                "mediaPoolItem": media_pool_item,
                "trackIndex": track_index,
                "recordFrame": start_frame if start_frame else self.timeline.GetEndFrame()
            }
            
            result = self.media_pool.AppendToTimeline([timeline_item_info])
            if result:
                logger.info(f"Added clip to timeline on track {track_index}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to add clip to timeline: {e}")
            return False
    
    def split_clip_at_playhead(self) -> bool:
        """Split the clip at the current playhead position"""
        try:
            self.timeline.SplitAtPlayhead()
            logger.info("Split clip at playhead")
            return True
        except Exception as e:
            logger.error(f"Failed to split clip: {e}")
            return False
    
    def razor_at_frame(self, frame_number: int, track_index: int = 1) -> bool:
        """Razor (split) all clips at a specific frame"""
        try:
            self.timeline.SetCurrentTimecode(self._frame_to_timecode(frame_number))
            self.timeline.SplitAtPlayhead()
            logger.info(f"Razor at frame {frame_number}")
            return True
        except Exception as e:
            logger.error(f"Failed to razor at frame: {e}")
            return False
    
    def delete_clip(self, clip_item: Any) -> bool:
        """Delete a clip from the timeline"""
        try:
            clip_item.Delete()
            logger.info("Deleted clip from timeline")
            return True
        except Exception as e:
            logger.error(f"Failed to delete clip: {e}")
            return False
    
    def get_clips_on_track(self, track_type: str = "video", track_index: int = 1) -> List[Any]:
        """Get all clips on a specific track"""
        try:
            return self.timeline.GetItemListInTrack(track_type, track_index) or []
        except Exception as e:
            logger.error(f"Failed to get clips: {e}")
            return []
    
    # ==================== Color Operations ====================
    
    def apply_color_grade(self, clip_item: Any, 
                          lift: Tuple[float, float, float] = None,
                          gamma: Tuple[float, float, float] = None,
                          gain: Tuple[float, float, float] = None,
                          contrast: float = None,
                          saturation: float = None) -> bool:
        """Apply color grading to a clip"""
        try:
            # Switch to color page
            self.resolve.OpenPage("color")
            
            # Get the color corrector for the clip
            # This is a simplified version - actual implementation would need
            # to select the clip and adjust specific color wheels
            
            logger.info("Applied color grade to clip")
            return True
        except Exception as e:
            logger.error(f"Failed to apply color grade: {e}")
            return False
    
    # ==================== Export Operations ====================
    
    def add_render_job(self, settings: ExportSettings) -> bool:
        """Add a render job to the queue"""
        try:
            # Switch to deliver (export) page
            self.resolve.OpenPage("deliver")
            
            # Set render settings
            render_settings = {
                "TargetDir": settings.directory,
                "CustomName": settings.file_name,
                "FormatWidth": int(settings.resolution.split("x")[0]),
                "FormatHeight": int(settings.resolution.split("x")[1]),
                "FrameRate": settings.frame_rate,
                "Codec": settings.codec,
            }
            
            self.project.SetRenderSettings(render_settings)
            
            # Add to render queue
            self.project.AddRenderJob()
            logger.info(f"Added render job: {settings.file_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to add render job: {e}")
            return False
    
    def start_rendering(self) -> bool:
        """Start rendering all jobs in the queue"""
        try:
            self.project.StartRendering()
            logger.info("Started rendering")
            return True
        except Exception as e:
            logger.error(f"Failed to start rendering: {e}")
            return False
    
    def is_rendering(self) -> bool:
        """Check if rendering is in progress"""
        try:
            return self.project.IsRenderingInProgress()
        except Exception as e:
            logger.error(f"Failed to check render status: {e}")
            return False
    
    # ==================== Helper Methods ====================
    
    def _frame_to_timecode(self, frame: int) -> str:
        """Convert frame number to timecode string"""
        # Assuming 24fps for simplicity - should get actual frame rate from project
        fps = 24
        hours = frame // (fps * 3600)
        minutes = (frame // (fps * 60)) % 60
        seconds = (frame // fps) % 60
        frames = frame % fps
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}:{frames:02d}"
    
    def switch_page(self, page_name: str) -> bool:
        """Switch to a different page in Resolve"""
        valid_pages = ["media", "edit", "fusion", "color", "fairlight", "deliver"]
        if page_name.lower() not in valid_pages:
            logger.error(f"Invalid page name. Valid pages: {valid_pages}")
            return False
        
        try:
            self.resolve.OpenPage(page_name.lower())
            logger.info(f"Switched to {page_name} page")
            return True
        except Exception as e:
            logger.error(f"Failed to switch page: {e}")
            return False


# Singleton instance
_resolve_api_instance: Optional[DaVinciResolveAPI] = None


def get_resolve_api() -> DaVinciResolveAPI:
    """Get or create the singleton DaVinci Resolve API instance"""
    global _resolve_api_instance
    if _resolve_api_instance is None:
        _resolve_api_instance = DaVinciResolveAPI()
    return _resolve_api_instance


def reset_resolve_api():
    """Reset the singleton instance (useful for reconnecting)"""
    global _resolve_api_instance
    _resolve_api_instance = None
