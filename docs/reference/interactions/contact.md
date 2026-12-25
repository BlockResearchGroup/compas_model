# Contacts

`Contact.region` is the computed Core `compas.geometry.PlanarRegion`, including
the exterior and any holes. `Contact.frame` stores the oriented contact frame.
Mesh and BRep representations are derived and cached on demand.

Add a Contact to a scene to draw its region and boundaries in Desktop.
Model-owned contacts appear under **Contacts** in the model's scene branch.

::: compas_model.interactions.contact
