---
name: zoom-pan
description: frappe-ui 1.1.0 keeps useZoomPan internal to the editor's image viewer; it binds its wheel listener once at mount and only if the container already exists, and it handles mouse and wheel only, with no touch gesture.
triggers: ["useZoomPan", "containerRef", "isEnabled", "handleWheel", "handlePanStart", "zoomIn", "zoomOut", "resetZoom", "zoomLevel", "panPosition", "ImageViewerModal", "ImageViewer", "openImageViewerModal", "frappe-ui/editor", "frappe-ui zoom pan wheel listener", "wheel zoom does not work", "there is no zoom or pan on the inserted image", "i cannot import useZoomPan", "the image viewer has no zoom buttons", "pinch zoom does not work on the phone", "scrolling the wheel over the image just scrolls the page", "zoom snaps back to 100"]
product: frappe-ui
verified_version: "1.1.0"
---

# useZoomPan

## paths

src/composables/useZoomPan.ts — useZoomPan, handleWheel, handlePanStart, zoomIn, zoomOut, resetZoom, snapThresholdLower, snapThresholdUpper
src/molecules/editor/components/ImageViewerModal.vue — useZoomPan, imageContainer
src/molecules/editor/extensions/image-viewer/imageViewerController.ts — openImageViewerModal
src/molecules/editor/extensions/image-group/ImageGroupNodeView.vue — ImageViewerModal
src/molecules/editor/index.ts — ImageViewer

## rules

MUST read `useZoomPan` as internal: neither `frappe-ui` nor `frappe-ui/experimental` nor the editor index exports it, and its only caller is `ImageViewerModal.vue`.
MUST reach zoom and pan through the editor's `ImageViewer` extension or an image group, which open `ImageViewerModal` already shown.
MUST expect the wheel listener to be added in `onMounted` and only when `containerRef` already holds an element, so a container rendered later by `v-if` never zooms on the wheel.
MUST expect both shipped callers to mount the modal with `show` true from the start — a fresh app per open, or a `v-if` on the modal — which is why their container exists at mount.
MUST expect the wheel handler to run in the capture phase with `passive: false` and to call `preventDefault` only while `isEnabled` is true and the event target is inside the container.
MUST expect zoom to clamp between 25 and 300 percent, to step by 25 on `zoomIn` and `zoomOut`, to use a damping of 0.5 with the control key held and 0.2 without, and to snap to 100 when a step crosses it.
MUST expect the pan position to reset to the origin whenever zoom falls from above 100 to 100 or below.
MUST expect panning to read mouse events on `document` only; the composable registers no touch handler, so pinch and drag do nothing on a phone.
MUST expect frappe-ui 0.1.105, which hrms/frontend and hrms/roster ship, to carry no `useZoomPan`, no `ImageViewerModal` and no `src/composables/` folder at all.

## values

zoom range: 25 to 300 percent
button step: 25
wheel damping: 0.5 with ctrlKey, 0.2 without
snap: to 100 when a step crosses it
listener: wheel, capture true, passive false, bound once in onMounted
pan input: mousemove and mouseup on document

## how

The composable assumes its container is on the page the moment the component mounts. It never watches `containerRef`, so the listener is added once or never. The shipped modal satisfies that by being created already open; a copy of the pattern that mounts the modal closed and opens it later gets buttons that zoom and a wheel that scrolls the page.
