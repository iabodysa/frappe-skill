---
name: zoom-pan
description: The installed frappe-ui ships no zoom-pan composable and no image-viewer modal at all; the text editor's own image insertion has no zoom or pan control.
triggers: ["useZoomPan", "containerRef", "handleWheel", "handlePanStart", "zoomIn", "zoomOut", "zoomLevel", "panPosition", "frappe-ui zoom pan wheel listener", "wheel zoom does not work", "there is no zoom or pan on the inserted image", "i cannot find useZoomPan in this version", "the image viewer has no zoom buttons", "scrolling the wheel over the inserted image just scrolls the page"]
product: frappe-ui
verified_version: "0.1.105"
---

# useZoomPan

## paths

src/components/TextEditor/InsertImage.vue — onImageSelect, addImage

## rules

MUST read `useZoomPan`, `ImageViewerModal.vue` and the whole `src/composables/` directory as absent from the installed frappe-ui; neither the composable nor any wheel, zoom or pan handler exists anywhere in the package at this version.
MUST expect the text editor's own image flow to stop at `InsertImage.vue`: a file picker, a base64 preview in the dialog, and `addImage` inserting the image at its natural size, with no wheel listener, no zoom bound and no pan.
NEVER cite `zoomIn`, `zoomOut`, `zoomLevel`, `panPosition` or any other name from a newer frappe-ui release as installed behaviour; this leaf exists to record that gap, not to describe a feature.

## how

A later frappe-ui release adds a `useZoomPan` composable and an `ImageViewerModal.vue` that uses it, wiring a wheel listener for zoom and a drag for pan over an inserted image. None of that ships in the version installed on this bench: there is no `src/composables/` directory, and the text editor's `InsertImage.vue` only picks a file and inserts it. A reader chasing wheel-zoom symptoms on this install is chasing a feature that is not there; the fix is to upgrade frappe-ui, not to find the missing listener.
