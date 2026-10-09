module.exports = ({ config }) => {
  const withEval = {
    ...config,
    extra: {
      ...config.extra,
      cadenceEval: process.env.CADENCE_EVAL === "1",
    },
  };

  if (process.env.CADENCE_RELEASE !== "1") {
    return withEval;
  }

  return {
    ...withEval,
    android: {
      ...config.android,
      blockedPermissions: [
        ...(config.android?.blockedPermissions ?? []),
        "android.permission.INTERNET",
      ],
    },
  };
};
