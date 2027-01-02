// The app's routes, and what the back button does when nothing is open.
import { useContext, useEffect, useLayoutEffect, useRef } from "react";
import { MemoryRouter, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { StageTargetPicker } from "@web/components/GoalStages/targetPicker";
import { Library } from "../screens/Library/Library";
import { NewStory } from "../screens/NewStory/NewStory";
import { BackContext } from "../ui/back";
import { parentPath, paths } from "../ui/paths";
import { SheetTargetPicker } from "../ui/SheetTargetPicker";
import { GameFrame } from "./GameFrame";

function BackToParent() {
  const stack = useContext(BackContext);
  const navigate = useNavigate();
  const location = useLocation();
  const path = useRef(location.pathname);
  useLayoutEffect(() => {
    path.current = location.pathname;
  });

  useEffect(() => {
    stack.setFallback(() => {
      const parent = parentPath(path.current);
      if (parent === null) return false;
      // Replaced, so no history piles up that nothing ever reads.
      void navigate(parent, { replace: true });
      return true;
    });
    return () => stack.setFallback(null);
  }, [stack, navigate]);
  return null;
}

function LibraryRoute() {
  const navigate = useNavigate();
  return <Library onOpen={(runId) => navigate(paths.game(runId))} onNewStory={() => navigate(paths.newStory)} />;
}

function NewStoryRoute() {
  const navigate = useNavigate();
  return (
    <NewStory
      onStarted={(runId) => navigate(paths.game(runId), { replace: true })}
      onCancel={() => navigate(paths.library, { replace: true })}
    />
  );
}

export function Navigation() {
  return (
    <MemoryRouter>
      <BackToParent />
      <StageTargetPicker.Provider value={SheetTargetPicker}>
        <Routes>
          <Route path="/" element={<LibraryRoute />} />
          {/* Deeper routes of a page are its own: `new/…`, `stories/:id/world/…`. */}
          <Route path="/new/*" element={<NewStoryRoute />} />
          <Route path="/stories/:runId/:page?/*" element={<GameFrame />} />
        </Routes>
      </StageTargetPicker.Provider>
    </MemoryRouter>
  );
}
