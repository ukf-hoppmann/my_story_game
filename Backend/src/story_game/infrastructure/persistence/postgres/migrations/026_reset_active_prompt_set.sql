-- The shipped prompt sets were retired: gemini_combined is now the default and
-- no set file is shipped. A stored choice would name a missing set, so clear it.
DELETE FROM active_prompt_set;
