# SPDX-License-Identifier: GPL-3.0-or-later

import math
from pathlib import Path

import blf
import bpy
import bpy.utils.previews
from bpy_extras import view3d_utils
from mathutils import Vector

_icons = None


def reference_object(context):
    obj = context.active_object
    if obj and obj.type == 'EMPTY' and obj.empty_display_type == 'IMAGE' and obj.data:
        return obj
    return None


def image_aspect(obj):
    width, height = obj.data.size
    aspect_x, aspect_y = obj.data.display_aspect
    width *= aspect_x
    height *= aspect_y
    longest = max(width, height)
    if min(width, height) <= 0:
        return None
    return Vector((width / longest, height / longest))


def meters_per_unit(scene):
    units = scene.unit_settings
    return units.scale_length if units.system != 'NONE' else 1.0


def scale_signature(obj, scene):
    aspect = image_aspect(obj)
    if aspect is None:
        return None
    physical_size = obj.empty_display_size * meters_per_unit(scene)
    basis = obj.matrix_world.to_3x3()
    horizontal = basis.col[0] * (aspect.x * physical_size)
    vertical = basis.col[1] * (aspect.y * physical_size)
    width, height = horizontal.length, vertical.length
    if not width or not height:
        return None
    return width, height, horizontal.dot(vertical) / (width * height)


def has_matching_scale(obj, scene):
    calibration = obj.reference_scale
    signature = scale_signature(obj, scene)
    return (
        calibration.image == obj.data
        and signature is not None
        and all(
            math.isclose(current, saved, rel_tol=1e-5, abs_tol=tolerance)
            for current, saved, tolerance in zip(signature, calibration.signature, (1e-10, 1e-10, 1e-5))
        )
    )


def pick_on_image(obj, region, region_data, mouse):
    aspect = image_aspect(obj)
    if aspect is None:
        return None
    inverse = obj.matrix_world.to_3x3()
    try:
        inverse.invert()
    except ValueError:
        return None
    center = obj.matrix_world.translation
    clamp = (center - region_data.view_location).length + region_data.view_distance + 1.0
    view_origin = view3d_utils.region_2d_to_origin_3d(region, region_data, mouse, clamp=clamp)
    view_direction = view3d_utils.region_2d_to_vector_3d(region, region_data, mouse)
    origin = inverse @ (view_origin - center)
    direction = inverse @ view_direction
    if abs(direction.z) <= 1e-6 * direction.length:
        return None
    depth = -origin.z / direction.z
    if region_data.is_perspective and depth < 0:
        return None
    local = (origin + direction * depth) / obj.empty_display_size
    x = local.x / aspect.x - obj.empty_image_offset[0]
    y = local.y / aspect.y - obj.empty_image_offset[1]
    if 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0:
        return x, y
    return None


def normalized_local_point(obj, uv):
    aspect = image_aspect(obj)
    return Vector((
        (uv[0] + obj.empty_image_offset[0]) * aspect.x,
        (uv[1] + obj.empty_image_offset[1]) * aspect.y,
        0.0,
    ))


class ReferenceScaleData(bpy.types.PropertyGroup):
    image: bpy.props.PointerProperty(type=bpy.types.Image)
    distance_mm: bpy.props.FloatProperty()
    signature: bpy.props.FloatVectorProperty(size=3)
    points_image: bpy.props.PointerProperty(type=bpy.types.Image)
    points: bpy.props.FloatVectorProperty(size=4)
    input_distance_mm: bpy.props.FloatProperty(
        name="Vzdialenosť (mm)", default=100.0, min=0.0, precision=4
    )


class REFSCALE_OT_apply(bpy.types.Operator):
    bl_idname = "reference_scale.apply"
    bl_label = "Použiť vzdialenosť"
    bl_options = {'UNDO', 'INTERNAL'}

    @classmethod
    def poll(cls, context):
        obj = reference_object(context)
        if obj and obj.is_editable and obj.reference_scale.points_image == obj.data:
            return True
        cls.poll_message_set("Najprv vyber dva body na obrázku.")
        return False

    def execute(self, context):
        obj = reference_object(context)
        if image_aspect(obj) is None:
            self.report({'ERROR'}, "Obrázok najprv načítaj v Blenderi.")
            return {'CANCELLED'}

        calibration = obj.reference_scale
        first = normalized_local_point(obj, calibration.points[:2])
        second = normalized_local_point(obj, calibration.points[2:])
        previous_size = obj.empty_display_size
        current = (obj.matrix_world.to_3x3() @ (second - first)).length * previous_size
        desired = calibration.input_distance_mm / (1000.0 * meters_per_unit(context.scene))
        if current <= 0 or desired <= 0:
            self.report({'ERROR'}, "Vyber dva rôzne body a zadaj kladnú vzdialenosť.")
            return {'CANCELLED'}

        new_size = previous_size * (desired / current)
        size_property = obj.bl_rna.properties["empty_display_size"]
        if not size_property.hard_min <= new_size <= size_property.hard_max:
            self.report({'ERROR'}, "Výsledná veľkosť je mimo rozsahu Blenderu.")
            return {'CANCELLED'}

        previous_location = obj.location.copy()
        anchor = obj.matrix_world @ (first * previous_size)
        obj.empty_display_size = new_size
        # Apply the anchor correction in the object's location coordinates.
        obj.location += obj.matrix_basis.to_3x3() @ (first * (previous_size - obj.empty_display_size))
        context.view_layer.update()

        actual = (obj.matrix_world.to_3x3() @ (second - first)).length * obj.empty_display_size
        anchor_error = ((obj.matrix_world @ (first * obj.empty_display_size)) - anchor).length
        signature = scale_signature(obj, context.scene)
        if (
            signature is None
            or not math.isclose(actual, desired, rel_tol=1e-5)
            or anchor_error > max(1e-6 * anchor.length, 1e-5 * desired)
        ):
            obj.empty_display_size = previous_size
            obj.location = previous_location
            context.view_layer.update()
            self.report({'ERROR'}, "Transformácie obrázka neumožnili zachovať prvý bod a požadovanú mierku.")
            return {'CANCELLED'}

        calibration.image = obj.data
        calibration.distance_mm = calibration.input_distance_mm
        calibration.signature = signature
        obj.lock_scale = (True, True, True)
        if context.area:
            context.area.tag_redraw()
        return {'FINISHED'}


class REFSCALE_OT_pick(bpy.types.Operator):
    bl_idname = "reference_scale.pick"
    bl_label = "Vybrať dva body"
    bl_description = "Označ dva body na obrázku pre kalibráciu mierky"
    bl_options = {'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = reference_object(context)
        return bool(
            obj and obj.is_editable and context.area and context.area.type == 'VIEW_3D'
            and not context.space_data.region_quadviews
        )

    def invoke(self, context, event):
        obj = reference_object(context)
        if image_aspect(obj) is None:
            self.report({'ERROR'}, "Obrázok najprv načítaj v Blenderi.")
            return {'CANCELLED'}

        self.object_name = obj.name
        self.image = obj.data
        self.area = context.area
        self.region = next(region for region in self.area.regions if region.type == 'WINDOW')
        self.region_data = context.space_data.region_3d
        self.first = None
        self.area.header_text_set("Kalibrácia: klikni na prvý bod. Esc zruší výber.")
        self.handler = bpy.types.SpaceView3D.draw_handler_add(self.draw_point, (), 'WINDOW', 'POST_PIXEL')
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def draw_point(self):
        context = bpy.context
        if self.first is None or context.area != self.area or context.region != self.region:
            return
        obj = reference_object(context)
        if not obj or obj.name != self.object_name or obj.data != self.image or image_aspect(obj) is None:
            return
        point = obj.matrix_world @ (normalized_local_point(obj, self.first) * obj.empty_display_size)
        position = view3d_utils.location_3d_to_region_2d(self.region, self.region_data, point)
        if position is not None:
            blf.position(0, position.x - 6, position.y - 7, 0)
            blf.size(0, 18)
            blf.color(0, 1.0, 0.85, 0.2, 1.0)
            blf.draw(0, "+")

    def cancel(self, context):
        bpy.types.SpaceView3D.draw_handler_remove(self.handler, 'WINDOW')
        self.area.header_text_set(None)
        self.area.tag_redraw()

    def modal(self, context, event):
        obj = reference_object(context)
        if (
            context.area != self.area or self.area.type != 'VIEW_3D'
            or not obj or obj.name != self.object_name or obj.data != self.image
            or (event.type in {'ESC', 'RIGHTMOUSE'} and event.value == 'PRESS')
        ):
            self.cancel(context)
            return {'CANCELLED'}

        if event.type != 'LEFTMOUSE' or event.value != 'PRESS':
            return {'PASS_THROUGH'}

        sidebar = next((region for region in self.area.regions if region.type == 'UI'), None)
        if sidebar and sidebar.width > 1 and (
            sidebar.x <= event.mouse_x < sidebar.x + sidebar.width
            and sidebar.y <= event.mouse_y < sidebar.y + sidebar.height
        ):
            return {'RUNNING_MODAL'}
        mouse = (event.mouse_x - self.region.x, event.mouse_y - self.region.y)
        if not (0 <= mouse[0] < self.region.width and 0 <= mouse[1] < self.region.height):
            return {'RUNNING_MODAL'}
        point = pick_on_image(obj, self.region, self.region_data, mouse)
        if point is None:
            self.report({'WARNING'}, "Klikni do plochy obrázka. Pomôže pohľad kolmo na obrázok.")
            return {'RUNNING_MODAL'}
        if self.first is None:
            self.first = point
            self.area.header_text_set("Kalibrácia: klikni na druhý bod. Esc zruší výber.")
            self.area.tag_redraw()
            return {'RUNNING_MODAL'}

        projected_distance = (Vector(self.first) - Vector(point)).length
        if projected_distance <= 1e-7:
            self.report({'WARNING'}, "Druhý bod musí byť na inom mieste.")
            return {'RUNNING_MODAL'}

        self.cancel(context)
        calibration = obj.reference_scale
        if (
            not calibration.is_property_set("input_distance_mm")
            and calibration.image == obj.data
            and calibration.distance_mm > 0
        ):
            calibration.input_distance_mm = calibration.distance_mm
        calibration.points = (*self.first, *point)
        calibration.points_image = obj.data
        self.report({'INFO'}, "V paneli Referencia zadaj vzdialenosť a klikni na Použiť vzdialenosť.")
        return {'FINISHED'}


class REFSCALE_OT_toggle_lock(bpy.types.Operator):
    bl_idname = "reference_scale.toggle_lock"
    bl_label = "Zmeniť zámok mierky"
    bl_options = {'UNDO', 'INTERNAL'}

    @classmethod
    def poll(cls, context):
        obj = reference_object(context)
        return bool(obj and obj.is_editable)

    def execute(self, context):
        obj = reference_object(context)
        lock = not all(obj.lock_scale)
        obj.lock_scale = (lock, lock, lock)
        return {'FINISHED'}


class REFSCALE_PT_panel(bpy.types.Panel):
    bl_label = "Mierka referencie"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Referencia"

    def draw(self, context):
        layout = self.layout
        obj = reference_object(context)
        if obj is None:
            layout.label(text="Vyber referenčný obrázok.", icon='IMAGE_DATA')
            return

        calibrated = has_matching_scale(obj, context.scene)
        status = "Kalibrované" if calibrated else "Nekalibrované"
        layout.label(text=status, icon_value=_icons["green" if calibrated else "red"].icon_id)
        if calibrated:
            layout.label(text=f"Použitá vzdialenosť: {obj.reference_scale.distance_mm:.6g} mm")
        layout.operator(REFSCALE_OT_pick.bl_idname, icon='EYEDROPPER')
        controls = layout.column(align=True)
        controls.enabled = obj.is_editable
        controls.prop(obj.reference_scale, "input_distance_mm")
        controls.operator(REFSCALE_OT_apply.bl_idname, icon='CHECKMARK')
        locked = all(obj.lock_scale)
        layout.operator(
            REFSCALE_OT_toggle_lock.bl_idname,
            text="Odomknúť mierku" if locked else "Zamknúť mierku",
            icon='LOCKED' if locked else 'UNLOCKED',
        )


classes = (
    ReferenceScaleData,
    REFSCALE_OT_apply,
    REFSCALE_OT_pick,
    REFSCALE_OT_toggle_lock,
    REFSCALE_PT_panel,
)


def register():
    global _icons

    _icons = bpy.utils.previews.new()
    for color in ("green", "red"):
        _icons.load(color, str(Path(__file__).with_name(f"{color}.png")), 'IMAGE')
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Object.reference_scale = bpy.props.PointerProperty(type=ReferenceScaleData)


def unregister():
    global _icons
    del bpy.types.Object.reference_scale
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    bpy.utils.previews.remove(_icons)
    _icons = None
