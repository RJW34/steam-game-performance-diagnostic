"""Game engine detection from supplied module/path evidence."""
from dataclasses import dataclass, field
from pathlib import Path
import re

from ..models import ModuleInfo


@dataclass
class EngineInfo:
    name: str = "Unknown"
    version: str = ""
    rendering_api: str = "Unknown"
    rendering_backend: str = ""
    scripting_runtime: str = ""
    physics_engine: str = ""
    audio_engine: str = ""
    supports_dx12: bool = False
    supports_vulkan: bool = False
    supports_ray_tracing: bool = False
    has_shader_cache: bool = False
    config_file_format: str = ""
    config_locations: list[str] = field(default_factory=list)
    known_perf_settings: list[str] = field(default_factory=list)
    engine_specific_tips: list[str] = field(default_factory=list)


class EngineDetector:
    """Detects engines without inspecting live processes."""

    ENGINE_SIGNATURES = {
        "Unity": {
            "dlls": ["UnityPlayer.dll", "mono-2.0-bdwgc.dll", "GameAssembly.dll"],
            "config_format": "json",
            "supports_dx12": True,
            "supports_vulkan": True,
        },
        "Unreal Engine 4": {
            "dlls": ["UE4Game.dll", "Engine.dll"],
            "patterns": ["UE4-", "UnrealEngine4"],
            "config_format": "ini",
            "supports_dx12": True,
            "supports_vulkan": True,
        },
        "Unreal Engine 5": {
            "dlls": ["UnrealEditor.dll", "UE5"],
            "patterns": ["UE5-"],
            "config_format": "ini",
            "supports_dx12": True,
            "supports_vulkan": True,
            "supports_ray_tracing": True,
        },
        "Source 2": {
            "dlls": ["engine2.dll", "vscript.dll"],
            "config_format": "cfg",
            "supports_vulkan": True,
        },
        "Godot": {
            "dlls": ["godot.windows.editor.x86_64.dll"],
            "config_format": "ini",
            "supports_vulkan": True,
        },
    }

    RENDER_API_DLLS = {
        "DirectX 12": ["d3d12.dll", "D3D12Core.dll"],
        "Vulkan": ["vulkan-1.dll", "amdvlk64.dll", "nvoglv64.dll"],
        "DirectX 11": ["d3d11.dll"],
        "OpenGL": ["opengl32.dll"],
    }

    PHYSICS_DLLS = {
        "PhysX": ["PhysX3.dll", "PhysX_64.dll", "PhysX3Common_x64.dll"],
        "Havok": ["havok.dll", "hkBase.dll"],
        "Bullet": ["BulletCollision.dll", "BulletDynamics.dll"],
    }

    AUDIO_DLLS = {
        "FMOD": ["fmod.dll", "fmodstudio.dll", "fmodex.dll"],
        "Wwise": ["AkSoundEngine.dll", "AkSoundEngineDLL.dll"],
        "CRIWARE": ["cri_ware_pcx64_le.dll", "crifsloader.dll"],
        "XAudio2": ["XAudio2_9.dll"],
    }

    def detect(self, modules: list[ModuleInfo] | None = None, pid: int | None = None) -> EngineInfo:
        if pid is not None and modules is None:
            raise NotImplementedError("Live process module inspection is excluded from this public seed")
        modules = modules or []
        result = EngineInfo()
        module_names = [module.name.lower() for module in modules]
        module_paths = [module.path.lower() for module in modules]

        for engine_name, signatures in self.ENGINE_SIGNATURES.items():
            if self._match_engine(signatures, module_names, module_paths):
                result.name = engine_name
                result.supports_dx12 = signatures.get("supports_dx12", False)
                result.supports_vulkan = signatures.get("supports_vulkan", False)
                result.supports_ray_tracing = signatures.get("supports_ray_tracing", False)
                result.config_file_format = signatures.get("config_format", "")
                break

        result.rendering_api = self._detect_render_api(module_names)
        result.physics_engine = self._detect_middleware(module_names, self.PHYSICS_DLLS)
        result.audio_engine = self._detect_middleware(module_names, self.AUDIO_DLLS)

        if result.name == "Unity":
            result = self._analyze_unity(result, modules)
        elif "Unreal" in result.name:
            result = self._analyze_unreal(result, modules)

        result.engine_specific_tips = self._get_engine_tips(result)
        return result

    def detect_from_exe(self, exe_path: Path) -> EngineInfo:
        result = EngineInfo()
        if not exe_path.exists():
            return result
        game_dir = exe_path.parent
        unity_indicators = [
            game_dir / "UnityPlayer.dll",
            game_dir / f"{exe_path.stem}_Data",
            game_dir / "MonoBleedingEdge",
        ]
        unreal_indicators = [
            game_dir / "Engine",
            game_dir / f"{exe_path.stem}" / "Binaries",
            game_dir / "UE4PrereqSetup_x64.exe",
            game_dir / "UE5PrereqSetup_x64.exe",
        ]
        if any(path.exists() for path in unity_indicators):
            result.name = "Unity"
            result.supports_dx12 = True
            result.supports_vulkan = True
            result.config_file_format = "json"
            result = self._analyze_unity(result, [])
        elif any(path.exists() for path in unreal_indicators):
            result.name = "Unreal Engine 4"
            result.supports_dx12 = True
            result.supports_vulkan = True
            result.config_file_format = "ini"
            result = self._analyze_unreal(result, [])
        result.engine_specific_tips = self._get_engine_tips(result)
        return result

    def _match_engine(self, signatures: dict, module_names: list[str], module_paths: list[str]) -> bool:
        if any(dll.lower() in module_names for dll in signatures.get("dlls", [])):
            return True
        all_paths = " ".join(module_paths)
        return any(pattern.lower() in all_paths for pattern in signatures.get("patterns", []))

    def _detect_render_api(self, module_names: list[str]) -> str:
        for api, dlls in self.RENDER_API_DLLS.items():
            if any(dll.lower() in module_names for dll in dlls):
                return api
        return "Unknown"

    def _detect_middleware(self, module_names: list[str], middleware_map: dict[str, list[str]]) -> str:
        for name, dlls in middleware_map.items():
            if any(dll.lower() in module_names for dll in dlls):
                return name
        return ""

    def _analyze_unity(self, info: EngineInfo, modules: list[ModuleInfo]) -> EngineInfo:
        names = [module.name.lower() for module in modules]
        if "gameassembly.dll" in names:
            info.scripting_runtime = "IL2CPP"
        elif "mono-2.0-bdwgc.dll" in names or "mono.dll" in names:
            info.scripting_runtime = "Mono"
        for module in modules:
            if "unity" in module.name.lower():
                match = re.search(r"(\d+\.\d+\.\d+)", module.path)
                if match:
                    info.version = match.group(1)
                break
        info.config_locations = [
            "%USERPROFILE%/AppData/LocalLow/<Company>/<ProductName>/",
            "<GameDir>/config.json",
            "<GameDir>/*_Data/boot.config",
        ]
        info.known_perf_settings = [
            "vSyncCount",
            "targetFrameRate",
            "qualityLevel",
            "shadowResolution",
            "antiAliasing",
            "asyncUploadBufferSize",
        ]
        info.has_shader_cache = True
        return info

    def _analyze_unreal(self, info: EngineInfo, modules: list[ModuleInfo]) -> EngineInfo:
        for module in modules:
            if "ue5" in module.path.lower():
                info.version = "5.x"
            elif "ue4" in module.path.lower():
                info.version = "4.x"
        info.config_locations = [
            "%LOCALAPPDATA%/<GameName>/Saved/Config/Windows/",
            "<GameDir>/Engine/Config/",
            "<GameDir>/<GameName>/Config/",
        ]
        info.known_perf_settings = [
            "r.VSync",
            "t.MaxFPS",
            "r.ScreenPercentage",
            "r.Streaming.PoolSize",
            "r.OneFrameThreadLag",
        ]
        info.has_shader_cache = True
        return info

    def _get_engine_tips(self, info: EngineInfo) -> list[str]:
        tips: list[str] = []
        if info.name == "Unity":
            tips.extend([
                "Try Unity rendering launch options only as reversible manual experiments",
                "Shader warmup/preloading can reduce compilation stutters",
                "Check quality and frame cap settings before system-level changes",
            ])
        elif "Unreal" in info.name:
            tips.extend([
                "Review Engine.ini overrides as reversible config experiments",
                "Use r.ScreenPercentage for render-scale testing",
                "Texture streaming pool changes should be validated against VRAM pressure",
            ])
        if info.rendering_api == "DirectX 12":
            tips.append("DX12 first-run shader compilation can explain early stutters")
        elif info.rendering_api == "Vulkan":
            tips.append("Vulkan pipeline caches can reduce repeat stutters")
        return tips
