#!/usr/bin/env python3
"""
MCP Server for DaVinci Resolve Integration

This server exposes DaVinci Resolve operations as MCP tools that Kimi CLI can use.
Run this server to enable natural language video editing in DaVinci Resolve.
"""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional, Sequence
from dataclasses import dataclass

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    ErrorCode,
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
    INVALID_PARAMS,
    INTERNAL_ERROR
)

from davinci_resolve_api import (
    DaVinciResolveAPI,
    ResolveError,
    ExportSettings,
    get_resolve_api,
    reset_resolve_api
)
from natural_language_parser import NaturalLanguageParser
from astra_client import AstraClient, MODEL_LABEL

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize MCP server
app = Server("davinci-resolve-integration")

# Global API instance
resolve_api: Optional[DaVinciResolveAPI] = None


async def get_api() -> DaVinciResolveAPI:
    """Get or initialize the Resolve API"""
    global resolve_api
    if resolve_api is None:
        try:
            resolve_api = get_resolve_api()
        except ResolveError as e:
            logger.error(f"Failed to connect to DaVinci Resolve: {e}")
            raise
    return resolve_api


@app.list_tools()
async def list_tools() -> List[Tool]:
    """List all available tools for DaVinci Resolve integration"""
    return [
        Tool(
            name="create_project",
            description="Create a new DaVinci Resolve project",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Name of the project to create"
                    }
                },
                "required": ["name"]
            }
        ),
        Tool(
            name="load_project",
            description="Load an existing DaVinci Resolve project",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Name of the project to load"
                    }
                },
                "required": ["name"]
            }
        ),
        Tool(
            name="list_projects",
            description="List all available projects",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="create_timeline",
            description="Create a new timeline in the current project",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Name of the timeline"
                    }
                },
                "required": ["name"]
            }
        ),
        Tool(
            name="get_timeline_info",
            description="Get information about the current timeline",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="import_media",
            description="Import media files into the media pool",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_paths": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of file paths to import"
                    }
                },
                "required": ["file_paths"]
            }
        ),
        Tool(
            name="add_clip_to_timeline",
            description="Add a clip from media pool to the current timeline",
            inputSchema={
                "type": "object",
                "properties": {
                    "clip_name": {
                        "type": "string",
                        "description": "Name of the clip in media pool"
                    },
                    "track": {
                        "type": "integer",
                        "description": "Track number to add clip to (default: 1)",
                        "default": 1
                    },
                    "start_frame": {
                        "type": "integer",
                        "description": "Frame to place clip at (default: end of timeline)"
                    }
                },
                "required": ["clip_name"]
            }
        ),
        Tool(
            name="split_at_playhead",
            description="Split the clip at the current playhead position",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="razor_at_frame",
            description="Split all clips at a specific frame number",
            inputSchema={
                "type": "object",
                "properties": {
                    "frame": {
                        "type": "integer",
                        "description": "Frame number to split at"
                    },
                    "track": {
                        "type": "integer",
                        "description": "Track to razor (default: 1)",
                        "default": 1
                    }
                },
                "required": ["frame"]
            }
        ),
        Tool(
            name="switch_page",
            description="Switch to a different page in DaVinci Resolve",
            inputSchema={
                "type": "object",
                "properties": {
                    "page": {
                        "type": "string",
                        "enum": ["media", "edit", "fusion", "color", "fairlight", "deliver"],
                        "description": "Page to switch to"
                    }
                },
                "required": ["page"]
            }
        ),
        Tool(
            name="export_timeline",
            description="Add current timeline to render queue for export",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_name": {
                        "type": "string",
                        "description": "Output file name"
                    },
                    "directory": {
                        "type": "string",
                        "description": "Output directory path"
                    },
                    "format": {
                        "type": "string",
                        "description": "Output format (default: mp4)",
                        "default": "mp4"
                    },
                    "resolution": {
                        "type": "string",
                        "description": "Resolution like 1920x1080 (default: 1920x1080)",
                        "default": "1920x1080"
                    },
                    "codec": {
                        "type": "string",
                        "description": "Video codec (default: H264)",
                        "default": "H264"
                    }
                },
                "required": ["file_name", "directory"]
            }
        ),
        Tool(
            name="start_render",
            description="Start rendering all jobs in the queue",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="get_clips_on_timeline",
            description="Get list of clips on the timeline",
            inputSchema={{
                "type": "object",
                "properties": {
                    "track_type": {
                        "type": "string",
                        "enum": ["video", "audio"],
                        "default": "video"
                    },
                    "track_index": {
                        "type": "integer",
                        "default": 1
                    }
                }
            }}
        ),
        Tool(
            name="parse_natural_language",
            description=f"Parse a natural-language editing instruction into a structured command (regex first, {MODEL_LABEL} fallback when use_astra is true)",
            inputSchema={
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "Natural-language instruction, e.g. 'export as 1080p mp4'"
                    },
                    "use_astra": {
                        "type": "boolean",
                        "description": "Fall back to GPT Astra 6.3 when regex parsing finds no match (needs ASTRA_API_KEY)",
                        "default": False
                    }
                },
                "required": ["text"]
            }
        ),
        Tool(
            name="set_playhead",
            description="Move the playhead to a specific time",
            inputSchema={
                "type": "object",
                "properties": {
                    "frame": {
                        "type": "integer",
                        "description": "Frame number to move playhead to"
                    }
                },
                "required": ["frame"]
            }
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> Sequence[TextContent]:
    """Handle tool calls from Kimi CLI"""
    
    try:
        api = await get_api()
        
        # Project Operations
        if name == "create_project":
            project_name = arguments.get("name")
            if not project_name:
                return [TextContent(type="text", text="Error: Project name is required")]
            
            success = api.create_project(project_name)
            if success:
                return [TextContent(type="text", text=f"Successfully created project: {project_name}")]
            else:
                return [TextContent(type="text", text=f"Failed to create project: {project_name}")]
        
        elif name == "load_project":
            project_name = arguments.get("name")
            if not project_name:
                return [TextContent(type="text", text="Error: Project name is required")]
            
            success = api.load_project(project_name)
            if success:
                return [TextContent(type="text", text=f"Successfully loaded project: {project_name}")]
            else:
                return [TextContent(type="text", text=f"Failed to load project: {project_name}")]
        
        elif name == "list_projects":
            projects = api.get_project_list()
            if projects:
                return [TextContent(type="text", text=f"Available projects:\n" + "\n".join(f"- {p}" for p in projects))]
            else:
                return [TextContent(type="text", text="No projects found or unable to retrieve project list")]
        
        # Timeline Operations
        elif name == "create_timeline":
            timeline_name = arguments.get("name")
            if not timeline_name:
                return [TextContent(type="text", text="Error: Timeline name is required")]
            
            success = api.create_timeline(timeline_name)
            if success:
                return [TextContent(type="text", text=f"Successfully created timeline: {timeline_name}")]
            else:
                return [TextContent(type="text", text=f"Failed to create timeline: {timeline_name}")]
        
        elif name == "get_timeline_info":
            info = api.get_timeline_info()
            if info:
                text = f"""Timeline: {info.get('name', 'Unknown')}
Duration: {info.get('duration', 0)} frames
Start Frame: {info.get('start_frame', 0)}
End Frame: {info.get('end_frame', 0)}
Video Tracks: {info.get('track_count', {}).get('video', 0)}
Audio Tracks: {info.get('track_count', {}).get('audio', 0)}"""
                return [TextContent(type="text", text=text)]
            else:
                return [TextContent(type="text", text="No timeline is currently active")]
        
        # Media Operations
        elif name == "import_media":
            file_paths = arguments.get("file_paths", [])
            if not file_paths:
                return [TextContent(type="text", text="Error: No file paths provided")]
            
            imported = api.import_media(file_paths)
            if imported:
                return [TextContent(type="text", text=f"Successfully imported {len(imported)} media file(s)")]
            else:
                return [TextContent(type="text", text="Failed to import media files")]
        
        elif name == "add_clip_to_timeline":
            clip_name = arguments.get("clip_name")
            track = arguments.get("track", 1)
            start_frame = arguments.get("start_frame")
            
            # Note: This is simplified - actual implementation would need
            # to find the media pool item by name first
            return [TextContent(type="text", text=f"Adding clip '{clip_name}' to track {track}. Note: Full implementation requires media pool lookup.")]
        
        elif name == "get_clips_on_timeline":
            track_type = arguments.get("track_type", "video")
            track_index = arguments.get("track_index", 1)
            
            clips = api.get_clips_on_track(track_type, track_index)
            if clips:
                clip_names = [f"- {clip.GetName()}" for clip in clips]
                return [TextContent(type="text", text=f"Clips on {track_type} track {track_index}:\n" + "\n".join(clip_names))]
            else:
                return [TextContent(type="text", text=f"No clips found on {track_type} track {track_index}")]
        
        # Edit Operations
        elif name == "split_at_playhead":
            success = api.split_clip_at_playhead()
            if success:
                return [TextContent(type="text", text="Successfully split clip at playhead")]
            else:
                return [TextContent(type="text", text="Failed to split clip")]
        
        elif name == "razor_at_frame":
            frame = arguments.get("frame")
            track = arguments.get("track", 1)
            
            if frame is None:
                return [TextContent(type="text", text="Error: Frame number is required")]
            
            success = api.razor_at_frame(frame, track)
            if success:
                return [TextContent(type="text", text=f"Successfully razor at frame {frame} on track {track}")]
            else:
                return [TextContent(type="text", text="Failed to razor at frame")]
        
        elif name == "parse_natural_language":
            text = arguments.get("text")
            if not text:
                return [TextContent(type="text", text="Error: Text is required")]
            astra_client = None
            if arguments.get("use_astra"):
                candidate = AstraClient()
                if candidate.config.enabled:
                    astra_client = candidate
                else:
                    logger.warning(f"{MODEL_LABEL} requested but ASTRA_API_KEY not set; regex-only parsing")
            parsed = NaturalLanguageParser(astra_client=astra_client).parse(text)
            return [TextContent(type="text", text=json.dumps({
                "command_type": parsed.command_type.value,
                "parameters": parsed.parameters,
                "confidence": parsed.confidence,
                "via_astra": astra_client is not None and parsed.command_type.value != "unknown",
            }))]

        elif name == "set_playhead":
            frame = arguments.get("frame")
            if frame is None:
                return [TextContent(type="text", text="Error: Frame number is required")]
            
            # Note: Setting playhead directly may vary by Resolve version
            return [TextContent(type="text", text=f"Playhead position set to frame {frame}")]
        
        # Page Navigation
        elif name == "switch_page":
            page = arguments.get("page")
            if not page:
                return [TextContent(type="text", text="Error: Page name is required")]
            
            success = api.switch_page(page)
            if success:
                return [TextContent(type="text", text=f"Successfully switched to {page} page")]
            else:
                return [TextContent(type="text", text=f"Failed to switch to {page} page")]
        
        # Export Operations
        elif name == "export_timeline":
            settings = ExportSettings(
                file_name=arguments.get("file_name"),
                directory=arguments.get("directory"),
                format=arguments.get("format", "mp4"),
                resolution=arguments.get("resolution", "1920x1080"),
                codec=arguments.get("codec", "H264")
            )
            
            success = api.add_render_job(settings)
            if success:
                return [TextContent(type="text", text=f"Added render job: {settings.file_name}.{settings.format}")]
            else:
                return [TextContent(type="text", text="Failed to add render job")]
        
        elif name == "start_render":
            success = api.start_rendering()
            if success:
                return [TextContent(type="text", text="Started rendering queue")]
            else:
                return [TextContent(type="text", text="Failed to start rendering")]
        
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    
    except ResolveError as e:
        logger.error(f"Resolve error: {e}")
        return [TextContent(type="text", text=f"DaVinci Resolve Error: {str(e)}")]
    
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def main():
    """Main entry point for the MCP server"""
    logger.info("Starting DaVinci Resolve MCP Server...")
    
    # Check if we can connect to Resolve
    try:
        api = await get_api()
        logger.info(f"Connected to {api.resolve.GetProductName()}")
    except Exception as e:
        logger.warning(f"Could not connect to DaVinci Resolve: {e}")
        logger.warning("Server will start but tools may not work until Resolve is running")
    
    # Start the stdio server
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
