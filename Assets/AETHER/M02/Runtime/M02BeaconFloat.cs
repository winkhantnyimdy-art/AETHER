using UnityEngine;

namespace Aether.M02
{
    /// <summary>
    /// M02.1 atmosphere: purely visual idle motion for the shrine beacon crystal
    /// (slow yaw spin + gentle bob). No gameplay role; safe to remove.
    /// </summary>
    public sealed class M02BeaconFloat : MonoBehaviour
    {
        [SerializeField] public float spinDegreesPerSecond = 9f;
        [SerializeField] public float bobAmplitude = 0.12f;
        [SerializeField] public float bobPeriod = 3.4f;

        private Vector3 basePosition;
        private float phase;

        private void OnEnable()
        {
            basePosition = transform.position;
            phase = 0f;
        }

        private void Update()
        {
            transform.Rotate(0f, spinDegreesPerSecond * Time.deltaTime, 0f, Space.Self);
            phase += Time.deltaTime * (Mathf.PI * 2f / bobPeriod);
            var p = basePosition;
            p.y += Mathf.Sin(phase) * bobAmplitude;
            transform.position = p;
        }
    }
}
