"""Global admin setting: create a scene image automatically every x turns.

It only says *when* an image is due. Creating one is the scene-image
capability's job, and the play screen connects the two.
"""

from .errors import SceneImageAutomationError, SceneImageAutomationErrorKind
from .models import (
    DEFAULT_SCENE_IMAGE_AUTOMATION,
    MAX_EVERY_TURNS,
    MIN_EVERY_TURNS,
    SceneImageAutomationSetting,
)
from .operations import (
    GetSceneImageAutomation,
    GetSceneImageAutomationRequest,
    SceneImageAutomationOperations,
    SetSceneImageAutomation,
    SetSceneImageAutomationRequest,
)
from .ports import (
    SceneImageAutomationSettingReader,
    SceneImageAutomationSettingWriter,
    SceneImageAutomationStoreError,
)

__all__ = [
    "DEFAULT_SCENE_IMAGE_AUTOMATION",
    "GetSceneImageAutomation",
    "GetSceneImageAutomationRequest",
    "MAX_EVERY_TURNS",
    "MIN_EVERY_TURNS",
    "SceneImageAutomationError",
    "SceneImageAutomationErrorKind",
    "SceneImageAutomationOperations",
    "SceneImageAutomationSetting",
    "SceneImageAutomationSettingReader",
    "SceneImageAutomationSettingWriter",
    "SceneImageAutomationStoreError",
    "SetSceneImageAutomation",
    "SetSceneImageAutomationRequest",
]
