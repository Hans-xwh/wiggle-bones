from .wiggle_core import reset_bone, build_list

import bpy
from bpy_extras import anim_utils
from bpy.types import Operator
from bpy.props import BoolProperty, EnumProperty


class WiggleCopy(Operator):
    """Copy active wiggle settings to selected bones"""
    bl_idname = "wiggle.copy"
    bl_label = "Copy Settings to Selected"
    
    @classmethod
    def poll(cls,context):
        return context.mode in ['POSE'] and context.active_pose_bone and (len(context.selected_pose_bones)>1)
    
    def execute(self,context):
        b = context.active_pose_bone
        context.scene.wiggle.syncing = True     #Doesn't really cause any problem, but there's no point in allowing sync here.

        for bone in context.selected_pose_bones:
            if not isinstance(bone, bpy.types.PoseBone) or bone == b: continue

            bone.wiggle.mute = b.wiggle.mute
            bone.wiggle.head = b.wiggle.head
            bone.wiggle.tail = b.wiggle.tail
            bone.wiggle.head_mute = b.wiggle.head_mute
            bone.wiggle.tail_mute = b.wiggle.tail_mute
        
            bone.wiggle.mass = b.wiggle.mass
            bone.wiggle.stiff = b.wiggle.stiff
            bone.wiggle.stretch = b.wiggle.stretch
            bone.wiggle.damp = b.wiggle.damp
            bone.wiggle.gravity = b.wiggle.gravity
            bone.wiggle.wind_ob = b.wiggle.wind_ob
            bone.wiggle.wind = b.wiggle.wind
            bone.wiggle.collider_type = b.wiggle.collider_type
            bone.wiggle.collider = b.wiggle.collider
            bone.wiggle.collider_collection = b.wiggle.collider_collection
            bone.wiggle.radius = b.wiggle.radius
            bone.wiggle.friction = b.wiggle.friction
            bone.wiggle.bounce = b.wiggle.bounce
            bone.wiggle.sticky = b.wiggle.sticky
            bone.wiggle.chain = b.wiggle.chain
        
            bone.wiggle.mass_head = b.wiggle.mass_head
            bone.wiggle.stiff_head = b.wiggle.stiff_head
            bone.wiggle.stretch_head = b.wiggle.stretch_head
            bone.wiggle.damp_head = b.wiggle.damp_head
            bone.wiggle.gravity_head = b.wiggle.gravity_head
            bone.wiggle.wind_ob_head = b.wiggle.wind_ob_head
            bone.wiggle.wind_head = b.wiggle.wind_head
            bone.wiggle.collider_type_head = b.wiggle.collider_type_head
            bone.wiggle.collider_head = b.wiggle.collider_head
            bone.wiggle.collider_collection_head = b.wiggle.collider_collection_head
            bone.wiggle.radius_head = b.wiggle.radius_head
            bone.wiggle.friction_head = b.wiggle.friction_head
            bone.wiggle.bounce_head = b.wiggle.bounce_head
            bone.wiggle.sticky_head = b.wiggle.sticky_head
            bone.wiggle.chain_head = b.wiggle.chain_head

        context.scene.wiggle.syncing = False

        return {'FINISHED'}

class WiggleReset(Operator):
    """Reset scene wiggle physics to rest state"""
    bl_idname = "wiggle.reset"
    bl_label = "Reset Physics"
    
    @classmethod
    def poll(cls,context):
        return context.scene.wiggle.enable and context.mode in ['OBJECT', 'POSE']
    
    def execute(self,context):
        context.scene.wiggle.reset = True
        context.scene.frame_set(context.scene.frame_current)
        context.scene.wiggle.reset = False
        rebuild = False
        for wo in context.scene.wiggle.list:
            ob = context.scene.objects.get(wo.name)
            if not ob:
                rebuild = True
                continue
            for wb in wo.list:
                b = ob.pose.bones.get(wb.name)
                if not b:
                    rebuild = True
                    continue
                reset_bone(b)
        context.scene.wiggle.lastframe = context.scene.frame_current
        if rebuild: build_list()
        return {'FINISHED'}

class WiggleSelect(Operator):
    """Select wiggle bones on selected objects in pose mode"""
    bl_idname = "wiggle.select"
    bl_label = "Select Enabled"

    @classmethod
    def poll(cls,context):
        return context.mode in ['POSE']

    def execute(self,context):
        bpy.ops.pose.select_all(action='DESELECT')
        rebuild = False

        #Makes select work on 4.5 LTS
        if bpy.app.version >= (5,0,0):
            def sel(pbone, val):
                pbone.select = val
        else:
            def sel(pbone, val):
                pbone.bone.select = val

        #Loopy loop to select bones
        for wo in context.scene.wiggle.list:
            ob = context.scene.objects.get(wo.name)
            if not ob:
                rebuild = True
                continue
            for wb in wo.list:
                b = ob.pose.bones.get(wb.name)
                if not b:
                    rebuild = True
                    continue
                sel(b, True)  # Select the pose bone directly
        if rebuild: build_list()
        return {'FINISHED'}
    
class WiggleBake(Operator):
    """Bake selected objects' visible wiggle bones to keyframes"""
    bl_idname = "wiggle.bake"
    bl_label = "Bake Wiggle"
    bl_options = {'REGISTER', 'UNDO'}
    
    @classmethod
    def poll(cls,context):
        return context.mode == 'POSE' and context.active_object and context.active_object.type == 'ARMATURE' and context.scene.wiggle.enable
    
    def execute(self,context):
        def push_nla(obj:bpy.types.Object) -> bpy.types.Action|None:    #Returns the action to be baked on, None creates a new one
            if not obj.animation_data or not obj.animation_data.action: return None
            action = obj.animation_data.action

            if context.scene.wiggle.bake_mode == 'NEW':
                action.use_fake_user = True
                return None

            elif context.scene.wiggle.bake_mode == 'OVERWRITE': 
                return obj.animation_data.action
            
            else:   #Push to NLA
                track = obj.animation_data.nla_tracks.new()
                track.name = action.name
                track.strips.new(action.name, int(action.frame_range[0]), action)

            return None

        #The following bake code is based on the Blender Bake operator.
        # https://projects.blender.org/blender/blender/src/branch/main/scripts/startup/bl_operators/anim.py

        #Build object-action pairs to bake
        objects = list(context.selected_objects)
        if context.active_object is not None and context.active_object not in objects:
            objects.append(context.active_object)

        obj_action_pairs:list[tuple[bpy.types.Object, bpy.types.Action|None]] = []
        for obj in objects:
            if obj.type != 'ARMATURE': continue
            if not (obj.wiggle.enable and not obj.wiggle.mute and not obj.wiggle.freeze) or len(obj.pose.bones) == 0: continue

            obj_action_pairs.append((obj, push_nla(obj)))

        if len(obj_action_pairs) == 0:
            self.report({'WARNING'}, message="Nothing to bake!")
            return {'CANCELLED'}
 
        #Preroll
        original_frame = context.scene.frame_current
        duration = context.scene.frame_end - context.scene.frame_start + 1 if context.scene.wiggle.loop else 0  #I hate math
        preroll = context.scene.wiggle.preroll
        context.scene.wiggle.is_preroll = False

        context.scene.frame_set(context.scene.frame_start)
        bpy.ops.wiggle.select()
        bpy.ops.wiggle.reset()

        context.scene.wiggle.is_preroll = True  #This affects DT so for a consistent bake, must be always true even with no preroll. Prevents restart on first frame too.
        while preroll >= 0:
            if context.scene.wiggle.loop:
                frame = context.scene.frame_end - (preroll % duration)
                context.scene.frame_set(frame)
            else:
                context.scene.frame_set(context.scene.frame_start - preroll - 1)
            preroll -= 1

        #Build config
        config = anim_utils.BakeOptions(
            only_selected = True,   #
            do_pose = True,         #
            do_object = False,
            do_visual_keying = True,#
            do_constraint_clear = False,
            do_parents_clear = False,
            do_clean = False,
            do_location = True,     #
            do_rotation = True,     #
            do_scale = True,        #
            do_bbone = False,
            do_custom_props = False,
        )

        #Bake
        baked_actions = anim_utils.bake_action_objects(
            object_action_pairs=obj_action_pairs,
            frames=range(context.scene.frame_start, context.scene.frame_end + 1),
            bake_options=config
        )

        #Rename actions
        for action, pair in zip(baked_actions, obj_action_pairs):    
            if action is None: continue #Not even sure if bake can return a none action lol

            obj = pair[0]
            obj.wiggle.freeze = True

            if context.scene.wiggle.bake_mode != 'OVERWRITE' or pair[1] is None:  #Always rename if an action was created
                action.name = f"{obj.name} - WiggleAction"

        context.scene.wiggle.is_preroll = False
        context.scene.frame_set(original_frame)

        return {'FINISHED'}

class WiggleRebuild(Operator):
    """Rebuild scene Wiggle Bones list"""
    bl_idname = "wiggle.rebuild"
    bl_label = "Rebuild Wiggle Scene"
    bl_description = "Force a rebuild of the scene's internal wiggle bones list. Helps unstuck physics."
    
    @classmethod
    def poll(cls,context):
        return context.scene.wiggle.enable and context.mode in ['OBJECT', 'POSE']

    def execute(self, context):
        build_list()
        context.scene.wiggle.is_preroll = False     #In case flag gets stuck

        return {'FINISHED'}

class WiggleLegacyCleanup(Operator):
    """Cleans up the messy properties left over by the legacy Wiggle 2 addon."""
    bl_idname = "wiggle.cleanup"
    bl_label = "Legacy Wiggle Clenup"
    bl_options = {"UNDO"}

    scope : EnumProperty(   #type: ignore
        name = "Scope",
        description= "",
        items=[('SCENE', "Scene", "All objects in current scene. Also cleans up scene properties."),
               ('SEL', "Selected", "Only selected objects (all bones in selected armatures)."),
               ],
        default= 'SCENE'
    )

    clean : BoolProperty(   #type: ignore
        name = "Clean",
        description = "Cleans up leftover properties set by the legacy Wiggle 2.",
        default= True
    )

    convert : BoolProperty( #type: ignore
        name = "Transfer to new Wiggle",
        description = "Copies the legacy properties to the new Wiggle addon structure before deleting them.",
        default= True
    )
    
    @classmethod
    def poll(cls,context):
        return context.mode in ['POSE', 'OBJECT']
    
    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self,
                width=300,
                title= "Legacy Wiggle Cleanup")
    
    def draw(self, context):
        layout = self.layout
        layout.prop(self, 'scope')
        layout.separator()
        layout.prop(self, 'clean')
        layout.prop(self, 'convert')


    def execute(self, context):
        objects = context.selected_objects if self.scope == 'SEL' else context.scene.objects

        obj_props = ['enable', 'mute', 'freeze']
        bone_props = ['enable', 'mute', 'head', 'tail', 'head_mute', 'tail_mute',       #This still better than some stuff the original Wiggle 2 did xd
                      'mass', 'stiff', 'stretch', 'damp', 'gravity', 'wind_ob', 'wind', 'chain',
                      'mass_head', 'stiff_head', 'stretch_head', 'damp_head', 'gravity_head', 'wind_ob_head', 'wind_head', 'chain_head',
                      'collider_type', 'collider', 'collider_collection', 'radius', 'friction', 'bounce', 'sticky',
                      'collider_type_head', 'collider_head', 'collider_collection_head', 'radius_head', 'friction_head', 'bounce_head', 'sticky_head']

        for obj in objects:
            if obj.type == 'ARMATURE':
                if "wiggle" in obj and self.clean: del obj["wiggle"]
                for pbone in obj.pose.bones:
                    for prop in bone_props:
                        if "wiggle" in pbone and self.clean: del pbone["wiggle"]
                        if not f"wiggle_{prop}" in pbone: continue

                        if self.convert: pbone.wiggle[prop] = pbone[f'wiggle_{prop}']
                        if self.clean: del pbone[f'wiggle_{prop}']

            for prop in obj_props:
                if not f"wiggle_{prop}" in obj: continue
                if self.convert: obj.wiggle[prop] = obj[f'wiggle_{prop}']
                if self.clean: del obj[f'wiggle_{prop}']


        if self.clean and 'wiggle_enable' in bpy.context.scene:
            del bpy.context.scene['wiggle_enable']

        if self.clean and 'wiggle' in bpy.context.scene:
            del bpy.context.scene['wiggle']

        build_list()

        return {'FINISHED'}
        

classes =[
    WiggleCopy,
    WiggleReset,
    WiggleSelect,
    WiggleBake,
    WiggleRebuild,
    WiggleLegacyCleanup
]

def register():
    for cl in classes:
        bpy.utils.register_class(cl)

def unregister():
    for cl in reversed(classes):
        bpy.utils.unregister_class(cl)