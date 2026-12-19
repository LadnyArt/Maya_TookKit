import importlib
import maya.cmds as cmds
import maya.mel as mel
import maya.utils as utils

MENU_NAME = "RiggingToolsMenu"
MENU_LABEL = "Rigging Tools"


def launch_main_toolbox(*args):
    import rigging_toolbox
    importlib.reload(rigging_toolbox)
    rigging_toolbox.show_ctrl_creator()


def launch_adv_toolbox(*args):
    import rigging_adv_toolbox
    importlib.reload(rigging_adv_toolbox)
    rigging_adv_toolbox.show_adv_toolbox()


def build_rigging_menu():
    if cmds.menu(MENU_NAME, exists=True):
        cmds.deleteUI(MENU_NAME)

    main_window = mel.eval("$tmp = $gMainWindow;")
    cmds.menu(MENU_NAME, label=MENU_LABEL, parent=main_window, tearOff=True)

    cmds.menuItem(label="Rigging Toolbox (Main)", command=launch_main_toolbox)
    cmds.menuItem(label="Rigging Toolbox (Advanced)", command=launch_adv_toolbox)
    cmds.menuItem(divider=True)
    cmds.menuItem(label="Reload Menu", command=lambda *_: build_rigging_menu())


utils.executeDeferred(build_rigging_menu)