"""HTTP routers exposed by the story-game API."""

from fastapi import APIRouter

from .admin_image import router as admin_image_router
from .admin_models import router as admin_models_router
from .admin_prompt_sets import router as admin_prompt_sets_router
from .admin_prompts import router as admin_prompts_router
from .admin_settings import router as admin_settings_router
from .authentication import router as authentication_router
from .diagnostics import router as diagnostics_router
from .prompt_profile import router as prompt_profile_router
from .runs import router as runs_router
from .scene_images import router as scene_images_router
from .settings import router as settings_router

router = APIRouter()
router.include_router(authentication_router)
router.include_router(runs_router)
router.include_router(prompt_profile_router)
router.include_router(diagnostics_router)
router.include_router(scene_images_router)
router.include_router(admin_prompts_router)
router.include_router(admin_models_router)
router.include_router(admin_prompt_sets_router)
router.include_router(admin_image_router)
router.include_router(admin_settings_router)
router.include_router(settings_router)

__all__ = ["router"]
