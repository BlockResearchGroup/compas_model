# Models in COMPAS Desktop

A Model appears as a branch in the standard Desktop Scene tree. Its
**Elements** group follows the model hierarchy and gives each element its
own scene occurrence for selection, visibility, and display settings.

Computed contacts appear in a sibling **Contacts** group, which starts hidden. Each
occurrence draws the contact's planar region and resolves its source contact
record in the model.

The model owns its elements and their evaluated geometry. Element occurrences
refer to the owning Model and an element GUID, so opening a saved Desktop
document binds each occurrence back to the same element within the Model.
Scene placement applies to the evaluated geometry, which already incorporates
the model and element transformations.

The scene hierarchy is created when you place the model. Create a new document
after adding, removing, or reparenting elements or recomputing contacts in Python.

Desktop's section and clip controls preview the displayed geometry. Use
`Model.section()` and `Model.clip()` to produce geometry results suitable for
inspection and downstream processing.

In an open Desktop window, use **Data → Import** to read an existing COMPAS
Model JSON file. Select the Model in the Data tab and choose **Data → Add to
Scene**.

- [Open a model in Desktop](../tutorial.md#visualise-in-compas-desktop)
- [Section and clip a model](../tutorial.md#section-and-clip-without-a-viewer)
