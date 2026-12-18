import { createContext, useContext, useState } from "react";

interface CrossFilterState {
  dimension?: string;
  value?: string;
  setFilter: (dimension: string, value: string) => void;
  clearFilter: () => void;
}

const CrossFilterContext = createContext<CrossFilterState>({
  setFilter: () => {},
  clearFilter: () => {},
});

export function CrossFilterProvider({ children }: { children: React.ReactNode }) {
  const [dimension, setDimension] = useState<string | undefined>();
  const [value, setValue] = useState<string | undefined>();
  return (
    <CrossFilterContext.Provider
      value={{
        dimension,
        value,
        setFilter: (d, v) => {
          setDimension(d);
          setValue(v);
        },
        clearFilter: () => {
          setDimension(undefined);
          setValue(undefined);
        },
      }}
    >
      {children}
    </CrossFilterContext.Provider>
  );
}

export function useCrossFilter() {
  return useContext(CrossFilterContext);
}
