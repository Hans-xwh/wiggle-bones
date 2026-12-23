# Changelog

## 1.2.0 - (2026/12/23)
### Bake Update
* Current Action handling is now a dropdown menu:  
    * **Push to NLA**: Moves the current Action to an NLA track and bakes into a new action. Same as previously selecting *Current Action to NLA*.  

    * **Write current Action**: Bakes into the current action, overwriting any keyframes on baked bones. Same as the old *Overwrite Current Action* option.  

    * **Create new Action**: Creates a new Action to bake into. Any previously assigned action in the Armature is unlinked, but preserved with a Fake User. This replaces the old behavior of leaving both options unchecked.  

  The default option is **Push to NLA**. If the Armature has no Action, a new one is always created.  

* Refactored Bake Wiggle Operator to be more reliable.  
* Added support for multi Armature baking.  
* Added **Smooth Viewport** option to keep the simulation stable when the viewport drops frames. Produces floatier physics during real time simulation, but does not affect baking.


## 1.1.2 - (2026/09/07)
### Bone Pinning
* Fixed simulation crashing when colliders were disabled in viewport, or in a disabled collection. 

## 1.1.1 - (2026/07/12) 
### Bone Pinning 
* Fixed inconsistencies in the UI. 
* Improved description of Bone properties. 


## 1.1.0 - (2026/07/11)
### Bone Pinning
* Reimplemented bone pinning system to be independent from Blender constraints. 
* Fixed a bug allowing `wiggle_reset()` to run in on invalid context. 
* Fixed a bug that could cause the simulation to crash when a bone had zero scale. 
* Fixed collisions being calculated on an invalid context (edit mode). 


## 1.0.2 - (2026/06/23)
* Fixed `Bake Wiggle` and `Select Enabled` on Blender 4.5 LTS. 
* Optimization: Removed an unnecessary View Layer update in `wiggle_pre()`. 


## 1.0.1 - (2026/06/06)
### Bone Sync  
* Added back sync functionality as an optional toggleable feature. 


## 1.0.0 - (2026/05/29)
### Revamp Update (Initial Release)  
* Changed file structure to be a proper extension. 
* Migrated properties into Property Groups. 
* Fixed display of the collision settings UI. 
* Restored preroll functionality when baking wiggle into keyframes. 
* Added an operator to clean up properties left by older versions of Wiggle 2. 
