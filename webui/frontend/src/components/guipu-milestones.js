/**
 * 归朴里程碑组件（占位）
 */
import { LitElement, html, css } from 'lit'

export class GuipuMilestones extends LitElement {
    static styles = css`
        :host { display: block; padding: 40px; text-align: center; }
        p { color: #6b7280; }
    `

    render() {
        return html`
            <div style="padding: 40px;">
                <h2 style="color: #7c3aed; margin-bottom: 16px;">🎯 里程碑</h2>
                <p>功能开发中...</p>
            </div>
        `
    }
}

customElements.define('guipu-milestones', GuipuMilestones)
