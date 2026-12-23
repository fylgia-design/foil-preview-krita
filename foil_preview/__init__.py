from krita import Krita, DockWidgetFactory, DockWidgetFactoryBase
from .docker import FoilDocker

Krita.instance().addDockWidgetFactory(DockWidgetFactory(
    "foil_preview_docker", DockWidgetFactoryBase.DockRight, FoilDocker))
