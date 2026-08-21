import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { AppLayout } from "./AppLayout";

describe("AppLayout", () => {
  it("renders primary navigation", () => {
    render(
      <MemoryRouter>
        <Routes>
          <Route element={<AppLayout />}>
            <Route index element={<p>home</p>} />
          </Route>
        </Routes>
      </MemoryRouter>,
    );
    for (const label of ["Dashboard", "New Work", "Jobs", "Models", "System", "Settings", "Reports"]) {
      expect(screen.getByRole("link", { name: label })).toBeInTheDocument();
    }
  });
});
